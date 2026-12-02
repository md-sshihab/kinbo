
from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.audit_logs.repositories import AuditLogRepository
from app.modules.shipping.repositories import ShippingRepository
from app.modules.shipping.services import ShippingService


def get_shipping_service(session: SessionDep) -> ShippingService:
    repo = ShippingRepository(session)
    audit_repo = AuditLogRepository(session)

    return ShippingService(
        repo=repo,
        audit_repo=audit_repo,
    )


ShippingServiceDep = Annotated[
    ShippingService,
    Depends(get_shipping_service),
]
