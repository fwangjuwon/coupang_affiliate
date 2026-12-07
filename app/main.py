from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.agent import router as agent_router
from app.api.content import router as content_router
from app.api.health import router as health_router
from app.api.knowledge import router as knowledge_router
from app.api.public import router as public_router
from app.api.tools import router as tools_router
from app.api.topics import router as topics_router
from app.core.logging import configure_logging
from app.services.coupang_service import CoupangAPIError, CoupangConfigurationError


async def coupang_error_handler(_: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=502, content={"detail": str(exc)})


def create_app() -> FastAPI:
    configure_logging()
    app = FastAPI(title="AI Affiliate Growth Agent", version="0.1.0")
    app.add_exception_handler(CoupangAPIError, coupang_error_handler)
    app.add_exception_handler(CoupangConfigurationError, coupang_error_handler)
    app.include_router(content_router, prefix="/content", tags=["content"])
    app.include_router(public_router, prefix="/public", tags=["public"])
    app.include_router(topics_router, prefix="/topics", tags=["topics"])
    app.include_router(health_router)
    app.include_router(tools_router, prefix="/tools", tags=["tools"])
    app.include_router(knowledge_router, prefix="/knowledge", tags=["knowledge"])
    app.include_router(agent_router, prefix="/agent", tags=["agent"])
    return app


app = create_app()

