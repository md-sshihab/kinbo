
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.modules.audit_logs.repositories import AuditLogRepository
from app.modules.audit_logs.services import AuditLogService


def get_audit_log_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AuditLogService:
    repository = AuditLogRepository(session)
    return AuditLogService(repository)


AuditLogServiceDep = Annotated[
    AuditLogService,
    Depends(get_audit_log_service),
]
