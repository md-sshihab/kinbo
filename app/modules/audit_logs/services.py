
import uuid
from typing import Any

from app.modules.audit_logs.repositories import AuditLogRepository
from app.modules.audit_logs.schemas import AuditLogRead


class AuditLogService:
    def __init__(self, repository: AuditLogRepository):
        self.repository = repository

    async def create_log(
        self,
        admin_id: uuid.UUID | None,
        action: str,
        resource_type: str,
        resource_id: str | None,
        description: str,
        old_values: dict[str, Any] | None = None,
        new_values: dict[str, Any] | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> AuditLogRead:
        log = await self.repository.create(
            {
                "admin_id": admin_id,
                "action": action,
                "resource_type": resource_type,
                "resource_id": resource_id,
                "description": description,
                "old_values": old_values,
                "new_values": new_values,
                "ip_address": ip_address,
                "user_agent": user_agent,
            }
        )

        return AuditLogRead.model_validate(log)

    async def get_logs(
        self,
        limit: int = 50,
        offset: int = 0,
        admin_id: uuid.UUID | None = None,
        resource_type: str | None = None,
        action: str | None = None,
    ) -> list[AuditLogRead]:
        logs = await self.repository.get_all(
            limit=limit,
            offset=offset,
            admin_id=admin_id,
            resource_type=resource_type,
            action=action,
        )

        return [
            AuditLogRead.model_validate(log)
            for log in logs
        ]
