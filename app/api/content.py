import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from langchain_openai import ChatOpenAI

from app.core.config import get_settings
from app.rag.retriever import KnowledgeRetriever
from app.services.content_service import ContentRequest, GeneratedContent, generate_content

logger = logging.getLogger(__name__)
router = APIRouter()


def get_content_llm() -> Any:
    settings = get_settings()
    if not settings.openai_api_key:
        raise HTTPException(status_code=503, detail="OPENAI_API_KEY가 설정되지 않았어요.")
    return ChatOpenAI(model=settings.content_model or settings.agent_model, api_key=settings.openai_api_key, temperature=0.6)


def get_content_retriever() -> Any:
    try:
        return KnowledgeRetriever.from_settings()
    except RuntimeError:
        logger.warning("knowledge retriever is not configured", exc_info=True)
        return None


@router.post("/generate", response_model=GeneratedContent)
async def generate(
    payload: ContentRequest,
    llm: Any = Depends(get_content_llm),
    retriever: Any = Depends(get_content_retriever),
) -> GeneratedContent:
    return await generate_content(payload, llm, retriever)
