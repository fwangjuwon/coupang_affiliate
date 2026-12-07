from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, HttpUrl

from app.services.coupang_service import CoupangService
from app.tools.coupang_best import get_best_products
from app.tools.coupang_deeplink import create_deeplink, create_product_deeplink
from app.tools.coupang_performance import get_performance
from app.tools.coupang_product import get_product_detail
from app.tools.coupang_search import search_products

router = APIRouter()


def get_coupang_service() -> CoupangService:
    return CoupangService.from_settings()


class PerformanceRequest(BaseModel):
    start_date: date
    end_date: date


class ProductDetailRequest(BaseModel):
    product_id: str | None = None
    product_url: HttpUrl | None = None


class DeeplinkRequest(BaseModel):
    url: HttpUrl


@router.post("/performance")
async def performance(
    payload: PerformanceRequest,
    service: CoupangService = Depends(get_coupang_service),
):
    return await get_performance(payload.start_date, payload.end_date, service)


@router.post("/product-detail")
async def product_detail(
    payload: ProductDetailRequest,
    service: CoupangService = Depends(get_coupang_service),
):
    return await get_product_detail(
        service=service,
        product_id=payload.product_id,
        product_url=str(payload.product_url) if payload.product_url else None,
    )


class BestProductsRequest(BaseModel):
    category_id: int
    limit: int = 5


@router.post("/best-products")
async def best_products(
    payload: BestProductsRequest,
    service: CoupangService = Depends(get_coupang_service),
):
    return await get_best_products(payload.category_id, service, payload.limit)


class SearchRequest(BaseModel):
    keyword: str = Field(min_length=1, max_length=50, pattern=r"\S")


@router.post("/search-products")
async def search(
    payload: SearchRequest,
    service: CoupangService = Depends(get_coupang_service),
):
    return await search_products(payload.keyword, service)


@router.get("/goldbox")
async def goldbox(service: CoupangService = Depends(get_coupang_service)):
    return await service.get_goldbox()


class ProductDeeplinkRequest(BaseModel):
    partner_url: HttpUrl


@router.post("/product-deeplink")
async def product_deeplink(
    payload: ProductDeeplinkRequest,
    service: CoupangService = Depends(get_coupang_service),
):
    try:
        return await create_product_deeplink(str(payload.partner_url), service)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="이 상품은 단축 링크를 만들 수 없어요.") from exc


@router.post("/deeplink")
async def deeplink(
    payload: DeeplinkRequest,
    service: CoupangService = Depends(get_coupang_service),
):
    try:
        return await create_deeplink(str(payload.url), service)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="https://www.coupang.com/ 으로 시작하는 주소만 지원해요.") from exc

