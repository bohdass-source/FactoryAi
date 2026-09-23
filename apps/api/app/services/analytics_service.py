from datetime import datetime, timedelta, timezone

from app.repositories import analytics_repository
from app.schemas.analytics import MTTRResponse


def period_start(days: int) -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=days)


async def get_mttr(session, days: int) -> MTTRResponse:
    row = await analytics_repository.mttr(session, period_start(days))
    return MTTRResponse(average_hours=round(float(row.average_hours or 0), 2), median_hours=round(float(row.median_hours or 0), 2), resolved_count=int(row.resolved_count or 0))
