"""Load knowledge/*.md, chunk, embed, and upsert into pgvector.

Usage:
    python scripts/ingest_knowledge.py
"""

import asyncio

from app.core.config import get_settings
from app.models.database import get_sessionmaker, init_models
from app.rag.embeddings import OpenAIEmbeddingClient
from app.rag.loader import load_markdown_documents
from app.rag.splitter import split_text
from app.rag.store import replace_document_chunks


async def main() -> None:
    settings = get_settings()
    if not settings.openai_api_key:
        raise SystemExit("OPENAI_API_KEY is not configured. Set it in .env before ingesting.")
    if not settings.database_url:
        raise SystemExit("DATABASE_URL is not configured. Set it in .env before ingesting.")

    await init_models()

    documents = load_markdown_documents(settings.knowledge_dir)
    if not documents:
        print(f"No markdown documents found under '{settings.knowledge_dir}'.")
        return

    embedding_client = OpenAIEmbeddingClient.from_settings()
    sessionmaker = get_sessionmaker()

    async with sessionmaker() as session:
        for document in documents:
            chunks = split_text(
                document.content,
                chunk_size=settings.rag_chunk_size,
                chunk_overlap=settings.rag_chunk_overlap,
            )
            if not chunks:
                continue

            embeddings = await embedding_client.embed(chunks)
            await replace_document_chunks(
                session=session,
                document_name=document.document_name,
                category=document.category,
                chunks=chunks,
                embeddings=embeddings,
            )
            print(f"Ingested {document.document_name} ({document.category or 'root'}): {len(chunks)} chunks")


if __name__ == "__main__":
    asyncio.run(main())
