from app.domain.product import ProductDetail
from app.services.coupang_service import CoupangService


async def get_product_detail(
    service: CoupangService,
    product_id: str | None = None,
    product_url: str | None = None,
) -> ProductDetail:
    if not product_id and not product_url:
        raise ValueError("Either product_id or product_url is required.")
    return await service.get_product_detail(product_id=product_id, product_url=product_url)

