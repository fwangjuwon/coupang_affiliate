from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    coupang_access_key: str | None = Field(default=None, alias="COUPANG_ACCESS_KEY")
    coupang_secret_key: str | None = Field(default=None, alias="COUPANG_SECRET_KEY")
    coupang_partner_id: str | None = Field(default=None, alias="COUPANG_PARTNER_ID")
    coupang_base_url: str = Field(default="https://api-gateway.coupang.com", alias="COUPANG_BASE_URL")
    llm_api_key: str | None = Field(default=None, alias="LLM_API_KEY")
    database_url: str | None = Field(default=None, alias="DATABASE_URL")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    embedding_model: str = Field(default="text-embedding-3-small", alias="EMBEDDING_MODEL")
    agent_model: str = Field(default="gpt-4o-mini", alias="AGENT_MODEL")
    content_model: str | None = Field(default=None, alias="CONTENT_MODEL")  # falls back to agent_model
    rag_chunk_size: int = Field(default=700, alias="RAG_CHUNK_SIZE")
    rag_chunk_overlap: int = Field(default=120, alias="RAG_CHUNK_OVERLAP")
    rag_top_k: int = Field(default=5, alias="RAG_TOP_K")
    knowledge_dir: str = Field(default="knowledge", alias="KNOWLEDGE_DIR")

    @property
    def coupang_configured(self) -> bool:
        return bool(self.coupang_access_key and self.coupang_secret_key and self.coupang_partner_id)

    @property
    def rag_configured(self) -> bool:
        return bool(self.openai_api_key and self.database_url)


@lru_cache
def get_settings() -> Settings:
    return Settings()

