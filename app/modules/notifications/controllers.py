
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.modules.notifications.dependencies import NotificationServiceDep
from app.modules.notifications.schemas import (
    NotificationList,
    NotificationRead,
)
from app.modules.users.dependencies import CurrentUserDep


router = APIRouter(
    prefix="/notifications",
    tags=["Notifications"],
)


@router.get(
    "",
    response_model=NotificationList,
    status_code=status.HTTP_200_OK,
)
async def get_my_notifications(
    current_user: CurrentUserDep,
    service: NotificationServiceDep,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
) -> NotificationList:
    return await service.get_notifications(
        user_id=current_user.id,
        page=page,
        page_size=page_size,
    )


@router.patch(
    "/read-all",
    status_code=status.HTTP_200_OK,
)
async def mark_all_notifications_read(
    current_user: CurrentUserDep,
    service: NotificationServiceDep,
) -> dict[str, int]:
    count = await service.mark_all_read(current_user.id)

    return {"marked_as_read": count}


@router.patch(
    "/{notification_id}/read",
    response_model=NotificationRead,
    status_code=status.HTTP_200_OK,
)
async def mark_notification_read(
    notification_id: UUID,
    current_user: CurrentUserDep,
    service: NotificationServiceDep,
) -> NotificationRead:
    return await service.mark_read(
        notification_id=notification_id,
        user_id=current_user.id,
    )
