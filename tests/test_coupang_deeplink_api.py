"""Signing and deeplink adapter tests. All HTTP is mocked; no real Coupang calls."""

import hashlib
import hmac
import json
from datetime import datetime, timezone

import httpx
import pytest
import respx

from app.core.config import Settings
from app.services.coupang_auth import build_authorization
from app.services.coupang_service import (
    BEST_CATEGORY_PATH,
    DEEPLINK_PATH,
    SEARCH_PATH,
    CoupangAPIError,
    CoupangService,
)
from app.tools.coupang_best import get_best_products
from app.tools.coupang_search import search_products

ORIGINAL_URL = "https://www.coupang.com/np/coupangglobal"


def _service() -> CoupangService:
    return CoupangService(
        Settings(
            _env_file=None,
            COUPANG_ACCESS_KEY="test-access",
            COUPANG_SECRET_KEY="test-secret",
            COUPANG_PARTNER_ID="test-partner",
            COUPANG_BASE_URL="https://api-gateway.coupang.com",
        )
    )


def test_build_authorization_signs_date_method_path_and_query_without_question_mark():
    header = build_authorization(
        "GET",
        "/some/path?a=1&b=2",
        access_key="ak",
        secret_key="sk",
        now=datetime(2026, 12, 5, 1, 2, 3, tzinfo=timezone.utc),
    )

    expected = hmac.new(b"sk", b"261205T010203ZGET/some/patha=1&b=2", hashlib.sha256).hexdigest()
    assert header == f"CEA algorithm=HmacSHA256, access-key=ak, signed-date=261205T010203Z, signature={expected}"


@pytest.mark.asyncio
@respx.mock
async def test_best_products_are_parsed_and_cached():
    CoupangService._best_cache.clear()
    route = respx.get(f"https://api-gateway.coupang.com{BEST_CATEGORY_PATH}/1017?limit=1").mock(
        return_value=httpx.Response(
            200,
            json={
                "rCode": "0",
                "rMessage": "",
                "data": [
                    {
                        "productId": 1,
                        "productName": "핫팩",
                        "productPrice": 9200.0,
                        "productImage": "https://image.example.com/a.jpg",
                        "productUrl": "https://link.coupang.com/re/example",
                        "categoryName": "생활용품",
                        "isRocket": True,
                        "isFreeShipping": False,
                    }
                ],
            },
        )
    )

    first = await get_best_products(1017, _service(), limit=1)
    second = await get_best_products(1017, _service(), limit=1)

    assert first == second
    assert first[0].price == 9200
    assert first[0].rank == 1  # taken from list order when the field is absent
    assert route.call_count == 1
    CoupangService._best_cache.clear()


@pytest.mark.asyncio
async def test_best_products_rejects_unknown_category():
    with pytest.raises(ValueError, match="Unknown category_id"):
        await get_best_products(9999, _service())


@pytest.mark.asyncio
@respx.mock
async def test_create_deeplink_parses_the_provider_response():
    route = respx.post(f"https://api-gateway.coupang.com{DEEPLINK_PATH}").mock(
        return_value=httpx.Response(
            200,
            json={
                "rCode": "0",
                "rMessage": "",
                "data": [
                    {
                        "originalUrl": ORIGINAL_URL,
                        "shortenUrl": "https://link.coupang.com/a/example",
                        "landingUrl": "https://link.coupang.com/re/example",
                    }
                ],
            },
        )
    )

    result = await _service().create_deeplink(ORIGINAL_URL)

    assert str(result.deeplink) == "https://link.coupang.com/a/example"
    request = route.calls.last.request
    assert json.loads(request.content) == {"coupangUrls": [ORIGINAL_URL]}
    assert request.headers["Authorization"].startswith("CEA algorithm=HmacSHA256, access-key=test-access")


@pytest.mark.asyncio
@respx.mock
@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(401, json={}),
        httpx.Response(200, json={"rCode": "400", "rMessage": "bad url", "data": []}),
        httpx.Response(429, json={}),
    ],
)
async def test_create_deeplink_reports_provider_failures(response):
    respx.post(f"https://api-gateway.coupang.com{DEEPLINK_PATH}").mock(return_value=response)

    with pytest.raises(CoupangAPIError):
        await _service().create_deeplink(ORIGINAL_URL)


@pytest.mark.asyncio
@respx.mock
async def test_search_reads_the_wrapped_product_list():
    CoupangService._best_cache.clear()
    route = respx.get(url__startswith=f"https://api-gateway.coupang.com{SEARCH_PATH}").mock(
        return_value=httpx.Response(
            200,
            json={
                "rCode": "0",
                "rMessage": "",
                "data": {
                    "landingUrl": "https://link.coupang.com/re/landing",
                    "productData": [
                        {"productId": 7, "productName": "신발", "productPrice": 23980, "productUrl": "https://link.coupang.com/re/x"}
                    ],
                },
            },
        )
    )

    result = await search_products("  여성   신발 ", _service())

    assert [product.name for product in result] == ["신발"]
    assert route.calls.last.request.url.params["keyword"] == "여성 신발"
    CoupangService._best_cache.clear()
