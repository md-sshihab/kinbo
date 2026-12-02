
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.modules.coupons.dependencies import CouponServiceDep
from app.modules.coupons.schemas import (
    CouponApply,
    CouponApplyRead,
    CouponCreate,
    CouponList,
    CouponRead,
    CouponUpdate,
)
from app.modules.users.dependencies import (
    AdminDep,
    CurrentUserDep,
    require_admin,
)


router = APIRouter(
    prefix="/coupons",
    tags=["Coupons"],
)


@router.post(
    "",
    response_model=CouponRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
async def create_coupon(
    data: CouponCreate,
    service: CouponServiceDep,
    admin: AdminDep,
) -> CouponRead:
    return await service.create_coupon(
        data=data,
        admin_id=admin.id,
    )


@router.get(
    "",
    response_model=CouponList,
    dependencies=[Depends(require_admin)],
)
async def get_coupons(
    service: CouponServiceDep,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> CouponList:
    return await service.get_coupons(page, page_size)


@router.get(
    "/{coupon_id}",
    response_model=CouponRead,
    dependencies=[Depends(require_admin)],
)
async def get_coupon(
    coupon_id: UUID,
    service: CouponServiceDep,
) -> CouponRead:
    return await service.get_coupon(coupon_id)


@router.patch(
    "/{coupon_id}",
    response_model=CouponRead,
    dependencies=[Depends(require_admin)],
)
async def update_coupon(
    coupon_id: UUID,
    data: CouponUpdate,
    service: CouponServiceDep,
    admin: AdminDep,
) -> CouponRead:
    return await service.update_coupon(
        coupon_id=coupon_id,
        data=data,
        admin_id=admin.id,
    )


@router.delete(
    "/{coupon_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin)],
)
async def delete_coupon(
    coupon_id: UUID,
    service: CouponServiceDep,
    admin: AdminDep,
) -> None:
    await service.delete_coupon(
        coupon_id=coupon_id,
        admin_id=admin.id,
    )


@router.post(
    "/apply",
    response_model=CouponApplyRead,
    status_code=status.HTTP_200_OK,
)
async def apply_coupon(
    data: CouponApply,
    current_user: CurrentUserDep,
    service: CouponServiceDep,
) -> CouponApplyRead:
    return await service.apply_coupon(
        user_id=current_user.id,
        code=data.code,
        order_amount=data.order_amount,
    )
