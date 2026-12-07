import time
from datetime import date
from typing import Any
from urllib.parse import urlencode

import httpx

from app.core.config import Settings, get_settings
from app.domain.performance import PerformancePeriod, PerformanceSummary
from app.domain.product import BestProduct, DeeplinkResult, ProductDetail
from app.services.coupang_auth import build_authorization

DEEPLINK_PATH = "/v2/providers/affiliate_open_api/apis/openapi/v1/deeplink"
BEST_CATEGORY_PATH = "/v2/providers/affiliate_open_api/apis/openapi/products/bestcategories"
SEARCH_PATH = "/v2/providers/affiliate_open_api/apis/openapi/products/search"
GOLDBOX_PATH = "/v2/providers/affiliate_open_api/apis/openapi/products/goldbox"
# The Partners API is rate limited, so identical best-product lookups are reused.
BEST_CACHE_TTL_SECONDS = 3600
# Error codes listed in the official API docs.
ERROR_HINTS = {
    "400": "invalid or unsupported request",
    "403": "forbidden; check the API keys and permissions",
    "429": "too many requests; wait before calling again",
    "500": "Coupang internal server error",
}


class CoupangConfigurationError(RuntimeError):
    pass


class CoupangSchemaNotImplementedError(NotImplementedError):
    pass


class CoupangAPIError(RuntimeError):
    pass


class CoupangService:
    # Shared across instances because a new service is built for every request.
    _best_cache: dict[tuple, tuple[float, list[BestProduct]]] = {}

    def __init__(self, settings: Settings):
        self.settings = settings

    @classmethod
    def from_settings(cls) -> "CoupangService":
        return cls(get_settings())

    def ensure_configured(self) -> None:
        if not self.settings.coupang_configured:
            raise CoupangConfigurationError("Coupang API credentials are not configured.")

    async def request(self, method: str, path: str, json: dict[str, Any] | None = None) -> dict[str, Any]:
        self.ensure_configured()
        url = f"{self.settings.coupang_base_url.rstrip('/')}/{path.lstrip('/')}"
        headers = self._signed_headers(method=method, path=path)
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.request(method, url, json=json, headers=headers)
            response.raise_for_status()
            return response.json()

    def _signed_headers(self, method: str, path: str) -> dict[str, str]:
        self.ensure_configured()
        authorization = build_authorization(
            method=method,
            uri="/" + path.lstrip("/"),
            access_key=self.settings.coupang_access_key,
            secret_key=self.settings.coupang_secret_key,
        )
        return {"Authorization": authorization}

    async def get_performance(self, start_date: date, end_date: date) -> PerformanceSummary:
        raise CoupangSchemaNotImplementedError(
            "Coupang performance endpoint/schema must be implemented from official API docs."
        )

    async def get_product_detail(
        self,
        product_id: str | None = None,
        product_url: str | None = None,
    ) -> ProductDetail:
        raise CoupangSchemaNotImplementedError(
            "Coupang product detail endpoint/schema must be implemented from official API docs."
        )

    async def _fetch_data(self, method: str, path: str, json: dict[str, Any] | None = None) -> list[dict]:
        try:
            body = await self.request(method, path, json=json)
        except httpx.HTTPStatusError as exc:
            status = str(exc.response.status_code)
            raise CoupangAPIError(f"Coupang API returned HTTP {status}: {ERROR_HINTS.get(status, 'request failed')}") from exc

        code = str(body.get("rCode"))
        if code != "0" or not body.get("data"):
            detail = body.get("rMessage") or ERROR_HINTS.get(code, "no data returned")
            raise CoupangAPIError(f"Coupang request failed (rCode={code}): {detail}")
        return body["data"]

    async def _cached_products(self, key: tuple, path: str, list_key: str | None = None) -> list[BestProduct]:
        cached = self._best_cache.get(key)
        if cached and time.monotonic() - cached[0] < BEST_CACHE_TTL_SECONDS:
            return cached[1]

        data = await self._fetch_data("GET", path)
        items = data[list_key] if list_key else data
        products = [self._to_product(item, position) for position, item in enumerate(items, start=1)]
        self._best_cache[key] = (time.monotonic(), products)
        return products

    @staticmethod
    def _to_product(item: dict, position: int) -> BestProduct:
        return BestProduct(
            # The documented example omits rank; list order is the fallback.
            rank=item.get("rank", position),
            product_id=str(item["productId"]),
            name=item["productName"],
            price=int(item["productPrice"]),
            category=item.get("categoryName"),
            image_url=item.get("productImage"),
            partner_url=item["productUrl"],
            is_rocket=item.get("isRocket", False),
            is_free_shipping=item.get("isFreeShipping", False),
        )

    async def get_best_products(self, category_id: int, limit: int) -> list[BestProduct]:
        return await self._cached_products(("best", category_id, limit), f"{BEST_CATEGORY_PATH}/{category_id}?limit={limit}")

    async def search_products(self, keyword: str, limit: int) -> list[BestProduct]:
        query = urlencode({"keyword": keyword, "limit": limit})
        # Search wraps the list: data = {"landingUrl": ..., "productData": [...]}.
        return await self._cached_products(("search", keyword, limit), f"{SEARCH_PATH}?{query}", "productData")

    async def get_goldbox(self) -> list[BestProduct]:
        return await self._cached_products(("goldbox",), GOLDBOX_PATH)

    async def create_deeplink(self, url: str) -> DeeplinkResult:
        data = await self._fetch_data("POST", DEEPLINK_PATH, json={"coupangUrls": [url]})
        return DeeplinkResult(original_url=data[0]["originalUrl"], deeplink=data[0]["shortenUrl"])


class FakeCoupangService(CoupangService):
    def __init__(
        self,
        performance: PerformanceSummary | None = None,
        product: ProductDetail | None = None,
        deeplink: DeeplinkResult | None = None,
    ):
        super().__init__(get_settings())
        self.performance = performance
        self.product = product
        self.deeplink = deeplink

    async def get_performance(self, start_date: date, end_date: date) -> PerformanceSummary:
        if self.performance is not None:
            return self.performance
        return PerformanceSummary(
            period=PerformancePeriod(start=start_date, end=end_date),
            clicks=0,
            orders=0,
            revenue=0,
            commission=0,
        )

    async def get_product_detail(
        self,
        product_id: str | None = None,
        product_url: str | None = None,
    ) -> ProductDetail:
        if self.product is None:
            raise CoupangSchemaNotImplementedError("fake product response not provided")
        return self.product

    async def create_deeplink(self, url: str) -> DeeplinkResult:
        if self.deeplink is None:
            raise CoupangSchemaNotImplementedError("fake deeplink response not provided")
        return self.deeplink
