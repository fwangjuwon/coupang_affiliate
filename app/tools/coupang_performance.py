from datetime import date

from app.domain.performance import PerformanceSummary
from app.services.coupang_service import CoupangService


async def get_performance(
    start_date: date,
    end_date: date,
    service: CoupangService,
) -> PerformanceSummary:
    return await service.get_performance(start_date=start_date, end_date=end_date)

