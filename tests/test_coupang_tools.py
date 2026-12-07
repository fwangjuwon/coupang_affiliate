from datetime import date

import pytest

from app.domain.performance import PerformancePeriod, PerformanceSummary
from app.domain.product import DeeplinkResult, ProductDetail
from app.services.coupang_service import CoupangSchemaNotImplementedError, CoupangService, FakeCoupangService
from app.tools.coupang_deeplink import create_deeplink
from app.tools.coupang_performance import get_performance
from app.tools.coupang_product import get_product_detail


@pytest.mark.asyncio
async def test_get_performance_returns_normalized_domain_model():
    expected = PerformanceSummary(
        period=PerformancePeriod(start=date(2026, 8, 1), end=date(2026, 8, 27)),
        clicks=1250,
        orders=38,
        revenue=520000,
        commission=15600,
    )
    service = FakeCoupangService(performance=expected)

    result = await get_performance(date(2026, 8, 1), date(2026, 8, 27), service)

    assert result == expected
    assert result.conversion_rate == pytest.approx(38 / 1250)


@pytest.mark.asyncio
async def test_get_product_detail_requires_identifier():
    service = FakeCoupangService()

    with pytest.raises(ValueError, match="Either product_id or product_url"):
        await get_product_detail(service=service)


@pytest.mark.asyncio
async def test_get_product_detail_returns_normalized_domain_model():
    expected = ProductDetail(
        product_id="123",
        name="Running Socks",
        price=12900,
        category="Sports",
        image_url="https://image.example.com/socks.jpg",
        product_url="https://www.coupang.com/vp/products/123",
    )
    service = FakeCoupangService(product=expected)

    result = await get_product_detail(service=service, product_id="123")

    assert result == expected


@pytest.mark.asyncio
async def test_create_deeplink_rejects_non_coupang_url():
    service = FakeCoupangService()

    with pytest.raises(ValueError, match="Only Coupang product URLs"):
        await create_deeplink("https://example.com/products/123", service)


@pytest.mark.asyncio
async def test_create_deeplink_returns_normalized_domain_model():
    expected = DeeplinkResult(
        original_url="https://www.coupang.com/vp/products/123",
        deeplink="https://link.coupang.com/a/example",
    )
    service = FakeCoupangService(deeplink=expected)

    result = await create_deeplink("https://www.coupang.com/vp/products/123", service)

    assert result == expected


@pytest.mark.asyncio
async def test_real_service_does_not_guess_undocumented_coupang_schema():
    service = CoupangService.from_settings()

    with pytest.raises(CoupangSchemaNotImplementedError):
        await service.get_performance(date(2026, 8, 1), date(2026, 8, 27))

