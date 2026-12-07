"""The server to expose publicly: the topic page and nothing else.

    npm run build:public --prefix frontend
    uvicorn app.public_app:app --port 8100
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.public import router as public_router
from app.core.logging import configure_logging

DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist-public"


def create_public_app() -> FastAPI:
    configure_logging()
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.include_router(public_router, prefix="/api/public")
    if DIST.exists():
        app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

        @app.get("/")
        async def index() -> FileResponse:
            return FileResponse(DIST / "public.html")

    return app


app = create_public_app()
