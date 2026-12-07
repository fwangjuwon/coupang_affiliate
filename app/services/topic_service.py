"""The topics and picks shown on the public page.

They live in public_topics.json, which is personal data and not committed.
Until it exists, public_topics.example.json is used.
"""

from pathlib import Path

from pydantic import BaseModel, Field, HttpUrl, field_validator

ROOT = Path(__file__).resolve().parents[2]
TOPICS_PATH = ROOT / "public_topics.json"
EXAMPLE_PATH = ROOT / "public_topics.example.json"


class Topic(BaseModel):
    name: str = Field(min_length=1, max_length=30)
    keywords: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("keywords")
    @classmethod
    def clean_keywords(cls, values: list[str]) -> list[str]:
        cleaned = [" ".join(value.split())[:50] for value in values]
        return list(dict.fromkeys(value for value in cleaned if value))


class Pick(BaseModel):
    """A product the owner chose by hand. Prices are left out because they go stale."""

    product_id: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=300)
    image_url: HttpUrl | None = None
    partner_url: HttpUrl
    comment: str = Field(default="", max_length=100)
    group: str = Field(default="", max_length=50)

    @field_validator("partner_url")
    @classmethod
    def must_be_partner_link(cls, value: HttpUrl) -> HttpUrl:
        if value.host != "link.coupang.com":
            raise ValueError("partner_url must be a link.coupang.com partner link")
        return value


class PublicPage(BaseModel):
    title: str = Field(min_length=1, max_length=40)
    intro: str = Field(default="", max_length=100)
    topics: list[Topic] = Field(min_length=1, max_length=10)
    pick_title: str = Field(default="복래집사 픽!", min_length=1, max_length=30)
    picks: list[Pick] = Field(default_factory=list, max_length=30)

    def keywords(self) -> set[str]:
        return {keyword for topic in self.topics for keyword in topic.keywords}


def load_page() -> PublicPage:
    source = TOPICS_PATH if TOPICS_PATH.exists() else EXAMPLE_PATH
    return PublicPage.model_validate_json(source.read_text(encoding="utf-8"))


def save_page(page: PublicPage) -> None:
    TOPICS_PATH.write_text(page.model_dump_json(indent=2), encoding="utf-8")
