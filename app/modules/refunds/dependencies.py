from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.audit_logs.repositories import AuditLogRepository
from app.modules.payments.repositories import PaymentRepository
from app.modules.refunds.repositories import RefundRepository
from app.modules.refunds.services import RefundService


def get_refund_service(session: SessionDep) -> RefundService:
    return RefundService(
        refund_repo=RefundRepository(session),
        payment_repo=PaymentRepository(session),
        audit_repo=AuditLogRepository(session),
    )


RefundServiceDep = Annotated[
    RefundService,
    Depends(get_refund_service),
]
