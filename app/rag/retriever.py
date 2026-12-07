from app.domain.knowledge import KnowledgeChunkResult
from app.models.database import get_sessionmaker
from app.rag.embeddings import EmbeddingClient
from app.rag.store import search_similar_chunks


class KnowledgeRetriever:
    def __init__(self, embedding_client: EmbeddingClient, top_k: int = 5):
        self._embedding_client = embedding_client
        self._top_k = top_k

    async def search(self, query: str) -> list[KnowledgeChunkResult]:
        if not query.strip():
            raise ValueError("query must not be empty")

        embeddings = await self._embedding_client.embed([query])
        query_embedding = embeddings[0]

        sessionmaker = get_sessionmaker()
        async with sessionmaker() as session:
            rows = await search_similar_chunks(session, query_embedding, self._top_k)

        return [
            KnowledgeChunkResult(
                document=chunk.document_name,
                category=chunk.category,
                chunk=chunk.content,
                score=round(1 - distance, 4),
            )
            for chunk, distance in rows
        ]

    @classmethod
    def from_settings(cls) -> "KnowledgeRetriever":
        from app.core.config import get_settings
        from app.rag.embeddings import OpenAIEmbeddingClient

        settings = get_settings()
        return cls(embedding_client=OpenAIEmbeddingClient.from_settings(), top_k=settings.rag_top_k)
