
from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.notifications.repositories import NotificationRepository
from app.modules.notifications.services import NotificationService


def get_notification_service(
    session: SessionDep,
) -> NotificationService:
    return NotificationService(
        notification_repo=NotificationRepository(session),
    )


NotificationServiceDep = Annotated[
    NotificationService,
    Depends(get_notification_service),
]
