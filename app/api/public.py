"""The only endpoint visitors can reach: the owner's saved page. It never calls Coupang."""

from fastapi import APIRouter

from app.services.topic_service import PublicPage, load_page

router = APIRouter()


@router.get("/topics", response_model=PublicPage)
async def topics() -> PublicPage:
    return load_page()
