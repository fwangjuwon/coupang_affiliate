from urllib.parse import parse_qs, urlencode, urlsplit

from app.domain.product import DeeplinkResult
from app.services.coupang_service import CoupangService


async def create_deeplink(url: str, service: CoupangService) -> DeeplinkResult:
    if not url.startswith(("https://www.coupang.com/", "http://www.coupang.com/")):
        raise ValueError("Only Coupang product URLs are supported for deeplink creation.")
    return await service.create_deeplink(url=url)


def product_page_url(partner_url: str) -> str:
    """Rebuild the product page address from a best-product tracking link.

    The deeplink API takes www.coupang.com addresses, while product APIs return
    long link.coupang.com links that carry the product ids as query parameters.
    """
    parts = urlsplit(partner_url)
    query = parse_qs(parts.query)
    page_key = query.get("pageKey", [""])[0]
    if parts.hostname != "link.coupang.com" or not page_key.isdigit():
        raise ValueError("This link does not identify a Coupang product.")

    options = {name: query[name][0] for name in ("itemId", "vendorItemId") if name in query}
    url = f"https://www.coupang.com/vp/products/{page_key}"
    return f"{url}?{urlencode(options)}" if options else url


async def create_product_deeplink(partner_url: str, service: CoupangService) -> DeeplinkResult:
    return await create_deeplink(product_page_url(partner_url), service)
