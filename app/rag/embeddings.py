import hashlib
from abc import ABC, abstractmethod

from openai import AsyncOpenAI

from app.core.config import get_settings


class EmbeddingClient(ABC):
    @abstractmethod
    async def embed(self, texts: list[str]) -> list[list[float]]: ...


class OpenAIEmbeddingClient(EmbeddingClient):
    def __init__(self, api_key: str, model: str):
        self._client = AsyncOpenAI(api_key=api_key)
        self._model = model

    @classmethod
    def from_settings(cls) -> "OpenAIEmbeddingClient":
        settings = get_settings()
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is not configured.")
        return cls(api_key=settings.openai_api_key, model=settings.embedding_model)

    async def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        response = await self._client.embeddings.create(model=self._model, input=texts)
        return [item.embedding for item in response.data]


class FakeEmbeddingClient(EmbeddingClient):
    """Deterministic, network-free embedding client for tests."""

    def __init__(self, dimensions: int = 8):
        self.dimensions = dimensions

    async def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(text) for text in texts]

    def _vector(self, text: str) -> list[float]:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        return [byte / 255 for byte in digest[: self.dimensions]]
