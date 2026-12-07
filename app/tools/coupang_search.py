from app.domain.product import BestProduct
from app.services.coupang_service import CoupangService


async def search_products(keyword: str, service: CoupangService, limit: int = 10) -> list[BestProduct]:
    keyword = " ".join(keyword.split())
    if not keyword:
        raise ValueError("keyword must not be empty")
    return await service.search_products(keyword=keyword, limit=limit)
