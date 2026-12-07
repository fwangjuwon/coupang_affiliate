from app.domain.product import BestProduct
from app.services.coupang_service import CoupangService

# Category codes from the official Partners API documentation.
BEST_CATEGORIES = {
    1001: "여성패션", 1002: "남성패션", 1010: "뷰티", 1011: "출산/유아동", 1012: "식품",
    1013: "주방용품", 1014: "생활용품", 1015: "홈인테리어", 1016: "가전디지털", 1017: "스포츠/레저",
    1018: "자동차용품", 1019: "도서/음반/DVD", 1020: "완구/취미", 1021: "문구/오피스",
    1024: "헬스/건강식품", 1025: "국내여행", 1026: "해외여행", 1029: "반려동물용품", 1030: "유아동패션",
}


async def get_best_products(category_id: int, service: CoupangService, limit: int = 5) -> list[BestProduct]:
    if category_id not in BEST_CATEGORIES:
        raise ValueError(f"Unknown category_id: {category_id}")
    if not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100.")
    return await service.get_best_products(category_id=category_id, limit=limit)
