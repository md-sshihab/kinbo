
import uuid

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit_logs.models import AuditLog


class AuditLogRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, data: dict) -> AuditLog:
        audit_log = AuditLog(**data)
        self.session.add(audit_log)
        await self.session.flush()
        await self.session.refresh(audit_log)
        return audit_log

    async def get_by_id(self, log_id: uuid.UUID) -> AuditLog | None:
        stmt = select(AuditLog).where(AuditLog.id == log_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all(
        self,
        limit: int = 50,
        offset: int = 0,
        admin_id: uuid.UUID | None = None,
        resource_type: str | None = None,
        action: str | None = None,
    ) -> list[AuditLog]:
        stmt = select(AuditLog)

        if admin_id:
            stmt = stmt.where(AuditLog.admin_id == admin_id)

        if resource_type:
            stmt = stmt.where(
                AuditLog.resource_type == resource_type
            )

        if action:
            stmt = stmt.where(AuditLog.action == action)

        stmt = (
            stmt
            .order_by(desc(AuditLog.created_at))
            .limit(limit)
            .offset(offset)
        )

        result = await self.session.execute(stmt)
        return list(result.scalars().all())
