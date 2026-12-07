"""Draft a blog / Instagram post for one product.

This is a fixed pipeline (knowledge search -> one LLM call), so it is plain code
rather than an agent. The disclosure notice and the partner link are attached
here so they can never be dropped or invented by the model.
"""

import logging
import re
from typing import Any, Literal

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field, HttpUrl, NonNegativeInt, field_validator, model_validator

logger = logging.getLogger(__name__)

DISCLOSURE = "이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."
_URL_RE = re.compile(r"https?://[^\s)\]>]+")
_MARKDOWN_RE = re.compile(r"^#{1,6}[ 	]+|\*\*", re.MULTILINE)  # keeps #hashtags
_QUANTITY_RE = re.compile(r"\d[\d,]*(?:\.\d+)?\s*(?:ml|kg|g|l|cm|mm|개입|개|매|팩|롤|정|시간|%)(?![a-z])", re.IGNORECASE)


def _quantities(text: str) -> dict[str, str]:
    return {re.sub(r"[\s,]", "", found).lower(): found for found in _QUANTITY_RE.findall(text)}


def unverified_quantities(body: str, source: str) -> list[str]:
    """Amounts in the draft that appear in neither the product data nor the writer's note."""
    known = _quantities(source)
    return [shown for key, shown in _quantities(body).items() if key not in known]


_CLICK_RE = re.compile(r"클릭|눌러|보러\s*가|구경하러|(?:댓글|DM|디엠)[^.!?]{0,12}(?:남겨|주세요|보내)")


def click_inducing_lines(body: str) -> list[str]:
    """Lines asking the reader to click or message; the operating policy treats these as invalid-click bait."""
    return [line.strip() for line in body.splitlines() if _CLICK_RE.search(line)]


NO_EXPERIENCE = (
    "없음. 작성자는 이 상품을 써본 적이 없습니다. 어떤 언어로도 1인칭 사용 경험(써봤다, 꺼냈다, 나의 비결 등)을 쓰지 않고, "
    "사용했을 때의 느낌이나 효과를 단정하지 않습니다."
)

CHANNEL_GUIDES = {
    "blog": """네이버 블로그 글. 공백 포함 1500~2000자.
첫 줄은 '제목:' 같은 머리말 없이 자연스러운 제목(30자 안팎)만.
이어서 아래 다섯 덩어리를 순서대로 쓰고, 덩어리마다 ■ 로 시작하는 자연스러운 소제목을 직접 지어 붙입니다.
1) 도입: 이 상품을 찾게 되는 상황 하나를 이야기하듯 5~7문장.
2) 상품 정보 정리: 상품명에서 읽히는 종류·용량·수량, 가격(작성 시점 기준), 배송. 정보마다 왜 보면 좋은지 설명.
3) 고를 때 확인할 점: 이런 종류의 상품을 살 때 상세페이지에서 확인할 항목 4가지. 항목마다 2~3문장. 이 상품이 그 특징을 가졌다고 말하지 않습니다.
4) 이런 경우에 맞아요 / 이런 경우라면 더 비교해 보세요: 각각 2~3가지.
5) 마무리: 앞 내용을 정리하는 3~4문장.
문단은 2~3문장씩 묶고 문단 사이에 빈 줄을 둡니다.""",
    "youtube": """유튜브 쇼츠 '제작 초안'(20~35초 세로 영상). 아래 제목을 그대로 사용해 섹션을 나눕니다.
■ 영상 콘셉트: 누구에게 어떤 순간을 보여줄지 한 줄
■ 제목 후보: 3개
■ 첫 3초 훅: 화면과 자막
■ 장면 구성: 5~7개. 장면마다 "[0~3초] 화면: / 자막: / 내레이션:" 형식
■ 썸네일 문구: 12자 이내 2개
■ 설명란: 2~3줄
■ 해시태그: 5~8개
■ 촬영 준비물: 직접 촬영할 장면에 필요한 것""",
    "instagram": """인스타그램 릴스 '제작 초안'. 아래 제목을 그대로 사용해 섹션을 나눕니다.
■ 커버 문구: 12자 이내 2개
■ 장면 구성: 4~6개. 장면마다 "[0~3초] 화면: / 자막:" 형식
■ 캡션: 첫 줄에 상황이 드러나는 한 문장, 이어서 짧은 줄 4~6개
■ 해시태그: 12~18개
■ 촬영 준비물""",
    "xiaohongshu": """샤오홍슈(小红书) 노트 초안. 게시할 내용은 간체 중국어로, 섹션 제목은 아래 한국어 그대로 씁니다.
■ 제목 후보: 중국어 3개, 20자 이내
■ 본문: 중국어. 짧은 단락, 이모지 약간
■ 태그: 중국어 해시태그 6~10개
■ 커버 문구: 중국어 2개
■ 한국어 번역: 위 제목 후보와 본문의 번역
가격은 원화(韩元)로 표기합니다. 중국에서 구매할 수 있다고 말하지 않습니다.""",
}

STYLE_GUIDES = {
    "empathy": "공감형. 독자가 겪는 구체적인 순간에서 시작해 눈에 그려지게 씁니다.",
    "short": "짧고 굵게. 군더더기를 빼고 분량을 평소의 절반 수준으로 줄입니다.",
    "review": "후기형. 작성자 메모에 적힌 경험만 1인칭으로 풀어 씁니다. 메모에 없는 경험, 기간, 효과는 만들지 않습니다.",
}

DISCLOSURE_ZH = "本内容为Coupang Partners推广活动的一部分，作者可从中获得一定佣金。"
_VIDEO_RIGHTS = "직접 찍었거나 사용 허락을 받은 영상·음악만 쓰기"
# Attached by code so the model can never drop or reword them.
CHECKLISTS = {
    "youtube": [
        "영상 첫 화면에 [광고] 자막 넣기",
        "맨 위의 고지 문구를 설명란 첫 줄에 넣기",
        "쇼츠 설명란·댓글 링크는 클릭이 안 되므로 프로필 링크나 긴 영상 설명란 이용하기",
        _VIDEO_RIGHTS,
    ],
    "instagram": [
        "맨 위의 고지 문구를 캡션 첫 줄에 넣기",
        "링크는 프로필 링크나 스토리 링크 스티커에 넣기",
        _VIDEO_RIGHTS,
    ],
    "xiaohongshu": [
        f"본문 첫 줄에 중국어 고지 넣기: {DISCLOSURE_ZH}",
        "중국어 표현은 번역과 대조해 확인하기",
        "외부 링크와 광고 게시에 대한 샤오홍슈 정책 확인하기",
        "보는 사람이 쿠팡에서 실제로 구매할 수 있는지 확인하기",
        _VIDEO_RIGHTS,
    ],
}


SYSTEM_PROMPT = """당신은 읽을 만한 정보를 쓰는 한국어 상품 콘텐츠 작가입니다.

잘 쓰는 법:
- 먼저 속으로 이 상품을 찾을 독자 한 명과 순간 하나를 정합니다. 시간, 장소, 하고 있는 행동이 보일 만큼 구체적으로.
- 상품 설명이 아니라 그 순간에서 시작합니다. "춥죠", "필요하죠"처럼 누구나 아는 말로 시작하지 않습니다.
- ✔ 줄은 "~한 분" 같은 넓은 분류가 아니라 각각 다른 장면을 씁니다.
- 같은 낱말과 같은 뜻의 문장을 반복하지 않습니다.
- 카테고리 이름은 글에 그대로 넣지 않습니다.
- 친구에게 말하듯 구어체 존댓말(~요)로, 짧게 끊어 씁니다.
- 추상적인 칭찬 대신 상품 정보에 있는 숫자(가격, 수량, 용량)를 보여줍니다.
- 이모지는 전체에서 3개 이하.
- 다음 표현은 쓰지 않습니다: 필수 아이템, 필수품, 소개합니다, 유용합니다, 적합합니다, 편리합니다,
  고려해 보세요, 추운 겨울철, 겨울이 다가오면, 많은 분들, 지금 바로 만나보세요.

반드시 지킬 것:
- 상품 정보와 작성자 메모에 없는 스펙, 성능, 지속 시간, 사용법, 리뷰, 할인율, 재고 상황을 지어내지 않습니다.
- 치료, 통증 완화, 건강 개선 같은 의학적 효과는 어떤 표현으로도 쓰지 않습니다.
- 품질, 안전성, 인기, 원산지를 보증하지 않습니다. 상품명에 적힌 표현은 옮길 수 있습니다.
- 성분, 자극 정도, 피부 타입 적합성처럼 상품 정보에 없는 특성은 이 상품의 것으로 말하지 않습니다.
- 상품명에 용량이나 수량이 없으면 숫자를 만들지 않습니다.
- 메모에 경험이 없으면 써본 것처럼 쓰지 않습니다.
- "무조건", "100%" 같은 단정과 거짓 긴급함("곧 품절")을 쓰지 않습니다.
- 링크를 클릭하거나 누르거나 방문하거나 구매해 달라고 요청·권유하는 문장을 쓰지 않습니다. 댓글이나 메시지를 남기라고도 하지 않습니다.
- 가격에는 "작성 시점 기준"을 짧게 덧붙입니다.
- 마크다운 기호(#, **)를 쓰지 않습니다.
- URL과 파트너스 수수료 고지 문구는 쓰지 않습니다. 시스템이 따로 붙입니다.
- 참고 자료는 글쓰기 기준으로만 사용하고, 이 상품과 무관한 내용은 가져오지 않습니다.
- 설명 없이 완성된 글만 출력합니다."""


class ContentProduct(BaseModel):
    name: str = Field(min_length=1, max_length=300)
    price: NonNegativeInt
    partner_url: HttpUrl
    category: str | None = None
    is_rocket: bool = False
    is_free_shipping: bool = False

    @field_validator("partner_url")
    @classmethod
    def must_be_partner_link(cls, value: HttpUrl) -> HttpUrl:
        if value.host != "link.coupang.com":
            raise ValueError("partner_url must be a link.coupang.com partner link")
        return value


class ContentRequest(BaseModel):
    product: ContentProduct
    channel: Literal["blog", "youtube", "instagram", "xiaohongshu"] = "blog"
    style: Literal["empathy", "short", "review"] = "empathy"
    note: str = Field(default="", max_length=1000)

    @model_validator(mode="after")
    def review_needs_experience(self):
        if self.style == "review" and not self.note.strip():
            raise ValueError("review style needs the writer's own experience in note")
        return self


class GeneratedContent(BaseModel):
    content: str
    link: str
    references: list[str]
    warnings: list[str] = []
    click_phrases: list[str] = []


async def generate_content(request: ContentRequest, llm: Any, retriever: Any) -> GeneratedContent:
    product = request.product

    chunks = []
    if retriever is not None:
        try:
            chunks = (await retriever.search(f"{product.category or ''} {product.name} {request.channel} 콘텐츠 작성"))[:3]
        except Exception:
            # A draft is still useful without the knowledge base; the response shows no references.
            logger.warning("knowledge search failed; writing without references", exc_info=True)

    facts = [
        f"상품명: {product.name}",
        f"가격: {product.price:,}원",
        f"카테고리: {product.category or '정보 없음'}",
        f"로켓배송: {'예' if product.is_rocket else '아니오'}",
        f"무료배송: {'예' if product.is_free_shipping else '정보 없음'}",
    ]
    prompt = "\n\n".join(
        [
            f"작성 형식: {CHANNEL_GUIDES[request.channel]}",
            f"글 스타일: {STYLE_GUIDES[request.style]}",
            "상품 정보:\n" + "\n".join(facts),
            f"작성자 메모:\n{request.note.strip() or NO_EXPERIENCE}",
            "참고 자료:\n" + ("\n---\n".join(chunk.chunk for chunk in chunks) or "없음"),
        ]
    )

    response = await llm.ainvoke([SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=prompt)])
    body = _MARKDOWN_RE.sub("", _URL_RE.sub("", str(response.content))).replace(DISCLOSURE, "").strip()

    link = str(product.partner_url)
    parts = [DISCLOSURE, body]
    if request.channel == "blog":
        parts.append(f"상품 링크: {link}")
    else:
        parts.append("■ 업로드 전 체크\n" + "\n".join(f"- {item}" for item in CHECKLISTS[request.channel]))

    return GeneratedContent(
        content="\n\n".join(parts),
        link=link,
        references=list(dict.fromkeys(chunk.document for chunk in chunks)),
        warnings=unverified_quantities(body, f"{product.name}\n{request.note}"),
        click_phrases=click_inducing_lines(body),
    )
