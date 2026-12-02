
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.modules.deliveries.dependencies import get_delivery_service
from app.modules.deliveries.models import DeliveryStatus
from app.modules.deliveries.schemas import (
    DeliveryAssign,
    DeliveryCreate,
    DeliveryList,
    DeliveryRead,
    DeliveryStatusUpdate,
    DeliveryTrackingEventRead,
)
from app.modules.deliveries.services import DeliveryService
from app.modules.users.dependencies import (
    AdminDep,
    CurrentUserDep,
    require_admin,
)


router = APIRouter(
    prefix="/deliveries",
    tags=["Deliveries"],
)


DeliveryServiceDep = Annotated[
    DeliveryService,
    Depends(get_delivery_service),
]


@router.post(
    "",
    response_model=DeliveryRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
async def create_delivery(
    data: DeliveryCreate,
    service: DeliveryServiceDep,
    admin: AdminDep,
) -> DeliveryRead:
    return await service.create_delivery(
        data=data,
        admin_id=admin.id,
    )


@router.patch(
    "/{delivery_id}/assign",
    response_model=DeliveryRead,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
async def assign_delivery(
    delivery_id: UUID,
    data: DeliveryAssign,
    service: DeliveryServiceDep,
    admin: AdminDep,
) -> DeliveryRead:
    return await service.assign_delivery(
        delivery_id=delivery_id,
        data=data,
        admin_id=admin.id,
    )


@router.patch(
    "/{delivery_id}/status",
    response_model=DeliveryRead,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
async def update_delivery_status(
    delivery_id: UUID,
    data: DeliveryStatusUpdate,
    service: DeliveryServiceDep,
    admin: AdminDep,
) -> DeliveryRead:
    return await service.update_status(
        delivery_id=delivery_id,
        status=data.status,
        failed_reason=data.failed_reason,
        admin_id=admin.id,
    )


@router.get(
    "/my",
    response_model=DeliveryList,
    status_code=status.HTTP_200_OK,
)
async def get_my_deliveries(
    current_user: CurrentUserDep,
    service: DeliveryServiceDep,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
) -> DeliveryList:
    return await service.get_deliveries(
        user_id=current_user.id,
        page=page,
        page_size=page_size,
    )


@router.get(
    "",
    response_model=DeliveryList,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
async def get_all_deliveries(
    service: DeliveryServiceDep,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
) -> DeliveryList:
    return await service.get_deliveries(
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{delivery_id}",
    response_model=DeliveryRead,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
async def get_delivery(
    delivery_id: UUID,
    service: DeliveryServiceDep,
) -> DeliveryRead:
    return await service.get_delivery(delivery_id)


@router.get(
    "/{delivery_id}/tracking-history",
    response_model=list[DeliveryTrackingEventRead],
    status_code=status.HTTP_200_OK,
)
async def get_delivery_tracking_history(
    delivery_id: UUID,
    current_user: CurrentUserDep,
    service: DeliveryServiceDep,
) -> list[DeliveryTrackingEventRead]:
    return await service.get_tracking_history(
        delivery_id=delivery_id,
        user_id=current_user.id,
    )
