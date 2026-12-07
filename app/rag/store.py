from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import KnowledgeDocumentChunk


async def replace_document_chunks(
    session: AsyncSession,
    document_name: str,
    category: str | None,
    chunks: list[str],
    embeddings: list[list[float]],
) -> None:
    if len(chunks) != len(embeddings):
        raise ValueError("chunks and embeddings must have the same length")

    await session.execute(
        delete(KnowledgeDocumentChunk).where(KnowledgeDocumentChunk.document_name == document_name)
    )
    for index, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
        session.add(
            KnowledgeDocumentChunk(
                document_name=document_name,
                category=category,
                chunk_index=index,
                content=chunk,
                embedding=embedding,
            )
        )
    await session.commit()


async def search_similar_chunks(
    session: AsyncSession,
    query_embedding: list[float],
    top_k: int,
) -> list[tuple[KnowledgeDocumentChunk, float]]:
    distance = KnowledgeDocumentChunk.embedding.cosine_distance(query_embedding)
    stmt = select(KnowledgeDocumentChunk, distance.label("distance")).order_by(distance).limit(top_k)
    result = await session.execute(stmt)
    return [(row[0], row[1]) for row in result.all()]
