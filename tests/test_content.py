from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from app.domain.knowledge import KnowledgeChunkResult
from app.services.content_service import DISCLOSURE, ContentRequest, generate_content, unverified_quantities, click_inducing_lines
from app.tools.coupang_deeplink import product_page_url

LINK = "https://link.coupang.com/re/example"


class _FakeLLM:
    def __init__(self, text: str):
        self.text = text
        self.messages = None

    async def ainvoke(self, messages):
        self.messages = messages
        return SimpleNamespace(content=self.text)


class _FakeRetriever:
    async def search(self, query: str):
        return [KnowledgeChunkResult(document="guide.md", chunk="작성 기준", score=0.5)]


class _BrokenRetriever:
    async def search(self, query: str):
        raise ConnectionError("db down")


def _request(channel: str = "blog", url: str = LINK) -> ContentRequest:
    return ContentRequest(product={"name": "핫팩", "price": 9200, "partner_url": url}, channel=channel)


@pytest.mark.asyncio
async def test_blog_draft_gets_disclosure_first_and_only_the_real_link():
    llm = _FakeLLM("제목\n본문 https://made-up.example.com/x")

    result = await generate_content(_request(), llm, _FakeRetriever())

    assert result.content.startswith(DISCLOSURE)
    assert result.content.endswith(LINK)
    assert "made-up" not in result.content
    assert result.references == ["guide.md"]
    assert "9,200원" in llm.messages[1].content


@pytest.mark.asyncio
async def test_instagram_caption_keeps_link_out_of_the_text():
    result = await generate_content(_request("instagram"), _FakeLLM("캡션"), None)

    assert LINK not in result.content
    assert result.link == LINK


@pytest.mark.asyncio
async def test_draft_is_still_written_when_knowledge_search_fails():
    result = await generate_content(_request(), _FakeLLM("본문"), _BrokenRetriever())

    assert result.references == []


def test_non_partner_link_is_rejected():
    with pytest.raises(ValidationError):
        _request(url="https://example.com/product")


def test_product_page_url_keeps_the_product_and_option_ids():
    link = "https://link.coupang.com/re/AFFSDP?lptag=AF1&pageKey=123&itemId=45&vendorItemId=67&traceid=x"

    assert product_page_url(link) == "https://www.coupang.com/vp/products/123?itemId=45&vendorItemId=67"


@pytest.mark.parametrize("link", ["https://example.com/?pageKey=123", "https://link.coupang.com/a/short"])
def test_product_page_url_rejects_links_without_a_product(link):
    with pytest.raises(ValueError):
        product_page_url(link)


def test_review_style_is_refused_without_the_writers_own_experience():
    product = {"name": "핫팩", "price": 9200, "partner_url": LINK}

    with pytest.raises(ValidationError, match="experience"):
        ContentRequest(product=product, style="review")
    assert ContentRequest(product=product, style="review", note="써봤어요").style == "review"


@pytest.mark.asyncio
@pytest.mark.parametrize("channel", ["youtube", "instagram", "xiaohongshu"])
async def test_production_drafts_get_disclosure_and_upload_checklist_from_code(channel):
    result = await generate_content(_request(channel), _FakeLLM("초안"), None)

    assert result.content.startswith(DISCLOSURE)
    assert "■ 업로드 전 체크" in result.content
    assert LINK not in result.content


@pytest.mark.asyncio
async def test_markdown_marks_are_removed_but_hashtags_stay_and_no_experience_is_stated():
    llm = _FakeLLM("## 제목\n**굵게**\n#핫팩 #겨울")

    result = await generate_content(_request("youtube"), llm, None)

    assert "## " not in result.content and "**" not in result.content
    assert "#핫팩 #겨울" in result.content
    assert "써본 적이 없습니다" in llm.messages[1].content


def test_amounts_missing_from_the_product_data_are_reported():
    body = "591ml 대용량이에요. 핫팩 100 g, 10개입. 1) 성분 확인"

    assert unverified_quantities(body, "핫팩 100g 10개입") == ["591ml"]


def test_lines_asking_for_clicks_are_reported():
    body = "따뜻한 방석이에요.\n상세페이지를 눌러보세요!\n댓글 남겨 주세요\n가격은 9,200원"

    assert click_inducing_lines(body) == ["상세페이지를 눌러보세요!", "댓글 남겨 주세요"]
