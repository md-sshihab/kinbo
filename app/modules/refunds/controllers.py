from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.modules.refunds.dependencies import RefundServiceDep
from app.modules.refunds.schemas import (
    RefundCreate,
    RefundList,
    RefundRead,
)
from app.modules.users.dependencies import AdminDep


router = APIRouter(
    prefix="/refunds",
    tags=["Refunds"],
)


@router.post(
    "/payments/{payment_id}",
    response_model=RefundRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_refund(
    payment_id: UUID,
    data: RefundCreate,
    service: RefundServiceDep,
    admin: AdminDep,
) -> RefundRead:
    return await service.create_refund(
        payment_id=payment_id,
        data=data,
        admin_id=admin.id,
    )


@router.get(
    "/payments/{payment_id}",
    response_model=list[RefundRead],
    status_code=status.HTTP_200_OK,
)
async def get_payment_refunds(
    payment_id: UUID,
    service: RefundServiceDep,
    admin: AdminDep,
) -> list[RefundRead]:
    return await service.get_payment_refunds(payment_id)


@router.get(
    "",
    response_model=RefundList,
    status_code=status.HTTP_200_OK,
)
async def get_all_refunds(
    service: RefundServiceDep,
    admin: AdminDep,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
) -> RefundList:
    refunds, total = await service.get_all_refunds(
        page=page,
        page_size=page_size,
    )

    return RefundList(items=refunds, total=total)


@router.get(
    "/{refund_id}",
    response_model=RefundRead,
    status_code=status.HTTP_200_OK,
)
async def get_refund(
    refund_id: UUID,
    service: RefundServiceDep,
    admin: AdminDep,
) -> RefundRead:
    return await service.get_refund(refund_id)


@router.post(
    "/{refund_id}/initiate",
    response_model=RefundRead,
    status_code=status.HTTP_200_OK,
)
async def initiate_refund(
    refund_id: UUID,
    service: RefundServiceDep,
    admin: AdminDep,
) -> RefundRead:
    return await service.initiate_refund(
        refund_id=refund_id,
        admin_id=admin.id,
    )


@router.post(
    "/{refund_id}/verify",
    response_model=RefundRead,
    status_code=status.HTTP_200_OK,
)
async def verify_refund(
    refund_id: UUID,
    service: RefundServiceDep,
    admin: AdminDep,
) -> RefundRead:
    return await service.verify_refund(
        refund_id=refund_id,
        admin_id=admin.id,
    )
