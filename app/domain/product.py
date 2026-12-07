from pydantic import BaseModel, HttpUrl, NonNegativeInt


class ProductDetail(BaseModel):
    product_id: str
    name: str
    price: NonNegativeInt | None = None
    category: str | None = None
    image_url: HttpUrl | None = None
    product_url: HttpUrl


class BestProduct(BaseModel):
    rank: int
    product_id: str
    name: str
    price: NonNegativeInt
    category: str | None = None
    image_url: HttpUrl | None = None
    partner_url: HttpUrl
    is_rocket: bool = False
    is_free_shipping: bool = False


class DeeplinkResult(BaseModel):
    original_url: HttpUrl
    deeplink: HttpUrl

