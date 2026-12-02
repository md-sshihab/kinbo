
from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.analytics.repositories import AnalyticsRepository
from app.modules.analytics.services import AnalyticsService

from app.modules.orders.repositories import OrderRepository
from app.modules.audit_logs.repositories import AuditLogRepository



def get_analytics_service(
    session: SessionDep,
) -> AnalyticsService:
    return AnalyticsService(
        analytics_repo=AnalyticsRepository(session),
        order_repo=OrderRepository(session),
        audit_log_repo=AuditLogRepository(session),
    )

AnalyticsServiceDep = Annotated[
    AnalyticsService,
    Depends(get_analytics_service),
]
