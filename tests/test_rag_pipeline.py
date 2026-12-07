import re

import pytest
import tiktoken

from app.domain.knowledge import KnowledgeChunkResult
from app.rag.embeddings import FakeEmbeddingClient
from app.rag.loader import load_markdown_documents
from app.rag.splitter import split_text
from app.tools.rag_search import search_knowledge

_ENCODING = tiktoken.get_encoding("cl100k_base")


def _word_indices(chunk: str) -> list[int]:
    return [int(match) for match in re.findall(r"word(\d+)", chunk)]


def test_load_markdown_documents_infers_category_from_folder():
    documents = load_markdown_documents("knowledge")

    assert documents, "expected seed knowledge documents to be present"
    by_name = {doc.document_name: doc for doc in documents}

    assert by_name["running_gear.md"].category == "categories"
    assert by_name["content_strategy.md"].category == "affiliate"
    assert "러닝화" in by_name["running_gear.md"].content


def test_load_markdown_documents_missing_dir_returns_empty():
    assert load_markdown_documents("does-not-exist") == []


def test_split_text_respects_chunk_size_and_overlap():
    text = " ".join(f"word{i}" for i in range(1000))

    chunks = split_text(text, chunk_size=100, chunk_overlap=20)

    assert len(chunks) > 1
    for chunk in chunks:
        assert len(_ENCODING.encode(chunk)) <= 100

    # consecutive chunks should overlap: chunk1 starts before chunk0 ends,
    # but still advances past chunk0's own start.
    first_indices = _word_indices(chunks[0])
    second_indices = _word_indices(chunks[1])
    assert second_indices[0] <= first_indices[-1]
    assert second_indices[0] > first_indices[0]


def test_split_text_rejects_invalid_overlap():
    with pytest.raises(ValueError):
        split_text("hello world", chunk_size=100, chunk_overlap=100)


def test_split_text_empty_string_returns_no_chunks():
    assert split_text("   ") == []


def test_split_text_never_breaks_a_multibyte_character():
    # A long run of Korean text with no paragraph breaks forces the word-level
    # fallback path; chunk boundaries must still land on whole words, never
    # mid-character (tiktoken's cl100k_base tokenizes Hangul at the byte level,
    # so naive token-index slicing can decode a chunk edge as U+FFFD).
    text = " ".join("여름철러닝용품추천" for _ in range(200))

    chunks = split_text(text, chunk_size=50, chunk_overlap=10)

    assert len(chunks) > 1
    for chunk in chunks:
        assert "�" not in chunk


@pytest.mark.asyncio
async def test_fake_embedding_client_is_deterministic():
    client = FakeEmbeddingClient(dimensions=4)

    first = await client.embed(["hello"])
    second = await client.embed(["hello"])

    assert first == second
    assert len(first[0]) == 4


class _FakeRetriever:
    def __init__(self, results: list[KnowledgeChunkResult]):
        self._results = results

    async def search(self, query: str) -> list[KnowledgeChunkResult]:
        if not query.strip():
            raise ValueError("query must not be empty")
        return self._results


@pytest.mark.asyncio
async def test_search_knowledge_tool_delegates_to_retriever():
    expected = [
        KnowledgeChunkResult(document="running_gear.md", category="categories", chunk="...", score=0.87)
    ]
    retriever = _FakeRetriever(expected)

    result = await search_knowledge("여름 러닝용품 고를 때 기준", retriever)

    assert result == expected


@pytest.mark.asyncio
async def test_search_knowledge_tool_rejects_empty_query():
    retriever = _FakeRetriever([])

    with pytest.raises(ValueError, match="query must not be empty"):
        await search_knowledge("   ", retriever)
