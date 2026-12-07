"""Owner-only editing of the public page topics. Never mounted on the public app."""

from fastapi import APIRouter

from app.services.topic_service import PublicPage, save_page

router = APIRouter()


@router.put("", response_model=PublicPage)
async def update_topics(page: PublicPage) -> PublicPage:
    save_page(page)
    return page
