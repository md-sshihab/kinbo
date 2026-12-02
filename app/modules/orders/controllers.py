import logging
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.modules.orders.dependencies import OrderServiceDep
from app.modules.orders.models import OrderStatus
from app.modules.orders.schemas import (
    OrderCreate,
    OrderList,
    OrderRead,
    OrderStatusUpdate,
)
from app.modules.users.dependencies import (
    AdminDep,
    CurrentUserDep,
    require_admin,
)
from fastapi import BackgroundTasks

from app.core.config import get_settings
from app.modules.orders.tasks import (
    send_order_confirmation_email,
    send_order_status_email,
)
from app.db.session import SessionDep
from app.modules.users.repositories import UserRepository


logger = logging.getLogger(__name__)
router = APIRouter(
    prefix="/orders",
    tags=["Orders"],
)


@router.post(
    "",
    response_model=OrderRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_order(
    data: OrderCreate,
    current_user: CurrentUserDep,
    service: OrderServiceDep,
) -> OrderRead:
    return await service.create_order(
        user_id=current_user.id,
        data=data,
    )


@router.get(
    "/my",
    response_model=OrderList,
    status_code=status.HTTP_200_OK,
)
async def get_my_orders(
    current_user: CurrentUserDep,
    service: OrderServiceDep,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
) -> OrderList:
    return await service.get_my_orders(
        user_id=current_user.id,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{order_id}",
    response_model=OrderRead,
    status_code=status.HTTP_200_OK,
)
async def get_order(
    order_id: UUID,
    current_user: CurrentUserDep,
    service: OrderServiceDep,
) -> OrderRead:
    return await service.get_order(
        order_id=order_id,
        user_id=current_user.id,
    )


@router.get(
    "",
    response_model=OrderList,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
async def get_all_orders(
    service: OrderServiceDep,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
) -> OrderList:
    return await service.get_all_orders(
        page=page,
        page_size=page_size,
    )



@router.patch(
    "/{order_id}/status",
    response_model=OrderRead,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
async def update_order_status(
    order_id: UUID,
    data: OrderStatusUpdate,
    service: OrderServiceDep,
    admin: AdminDep,
    background_tasks: BackgroundTasks,
    session: SessionDep,
) -> OrderRead:
    result = await service.update_status(
        order_id=order_id,
        status=data.status,
        admin_id=admin.id,
    )

    settings = get_settings()

    logger.warning(
        "Email check: enabled=%s, order_id=%s",
        settings.SMTP_ENABLED,
        result.id,
    )

    email_statuses = {
        OrderStatus.CONFIRMED,
        OrderStatus.SHIPPED,
        OrderStatus.DELIVERED,
    }

    if settings.SMTP_ENABLED and data.status in email_statuses:
        user = await UserRepository(session).get_by_id(result.user_id)

        if user:
            if data.status == OrderStatus.CONFIRMED:
                background_tasks.add_task(
                    send_order_confirmation_email,
                    email=user.email,
                    full_name=user.full_name,
                    order_id=str(result.id),
                    total_amount=str(result.total_amount),
                )
            else:
                background_tasks.add_task(
                    send_order_status_email,
                    email=user.email,
                    full_name=user.full_name,
                    order_id=str(result.id),
                    status=data.status.value,
                )

            logger.warning(
                "Order status email task scheduled: order=%s status=%s",
                result.id,
                data.status.value,
            )

    return result
