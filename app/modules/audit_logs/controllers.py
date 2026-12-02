
from typing import Annotated
import uuid

from fastapi import APIRouter, Depends, Query, status

from app.modules.audit_logs.dependencies import AuditLogServiceDep
from app.modules.audit_logs.schemas import AuditLogRead
from app.modules.users.dependencies import require_admin


router = APIRouter(
    prefix="/audit-logs",
    tags=["Audit Logs"],
    dependencies=[Depends(require_admin)],
)


@router.get(
    "",
    response_model=list[AuditLogRead],
    status_code=status.HTTP_200_OK,
)
async def get_audit_logs(
    service: AuditLogServiceDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    admin_id: uuid.UUID | None = None,
    resource_type: str | None = None,
    action: str | None = None,
):
    return await service.get_logs(
        limit=limit,
        offset=offset,
        admin_id=admin_id,
        resource_type=resource_type,
        action=action,
    )
