from app.domain.knowledge import KnowledgeChunkResult
from app.rag.retriever import KnowledgeRetriever


async def search_knowledge(query: str, retriever: KnowledgeRetriever) -> list[KnowledgeChunkResult]:
    return await retriever.search(query)
