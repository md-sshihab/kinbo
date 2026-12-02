
from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.audit_logs.repositories import AuditLogRepository
from app.modules.coupons.repositories import CouponRepository
from app.modules.coupons.services import CouponService


def get_coupon_service(session: SessionDep) -> CouponService:
    return CouponService(
        coupon_repo=CouponRepository(session),
        audit_repo=AuditLogRepository(session),
    )


CouponServiceDep = Annotated[
    CouponService,
    Depends(get_coupon_service),
]
