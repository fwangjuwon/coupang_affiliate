from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.rag.retriever import KnowledgeRetriever
from app.tools.rag_search import search_knowledge

router = APIRouter()


def get_knowledge_retriever() -> KnowledgeRetriever:
    return KnowledgeRetriever.from_settings()


class KnowledgeSearchRequest(BaseModel):
    query: str


@router.post("/search")
async def knowledge_search(
    payload: KnowledgeSearchRequest,
    retriever: KnowledgeRetriever = Depends(get_knowledge_retriever),
):
    return await search_knowledge(payload.query, retriever)
