
from datetime import datetime, timezone
from uuid import UUID

from app.core.exceptions.errors import NotFoundError
from app.modules.notifications.models import Notification
from app.modules.notifications.repositories import NotificationRepository
from app.modules.notifications.schemas import (
    NotificationCreate,
    NotificationList,
    NotificationRead,
)


class NotificationService:
    def __init__(
        self,
        notification_repo: NotificationRepository,
    ):
        self.notification_repo = notification_repo

    async def create_notification(
        self,
        data: NotificationCreate,
    ) -> NotificationRead:
        notification = Notification(
            user_id=data.user_id,
            notification_type=data.notification_type,
            title=data.title,
            message=data.message,
        )

        created = await self.notification_repo.create(notification)

        return NotificationRead.model_validate(created)

    async def get_notifications(
        self,
        user_id: UUID,
        page: int = 1,
        page_size: int = 10,
    ) -> NotificationList:
        notifications, total, unread_count = (
            await self.notification_repo.get_by_user(
                user_id,
                page,
                page_size,
            )
        )

        return NotificationList(
            items=[
                NotificationRead.model_validate(item)
                for item in notifications
            ],
            total=total,
            unread_count=unread_count,
        )

    async def mark_read(
        self,
        notification_id: UUID,
        user_id: UUID,
    ) -> NotificationRead:
        notification = await self.notification_repo.get_by_id_for_update(
            notification_id
        )

        if notification is None or notification.user_id != user_id:
            raise NotFoundError(
                "Notification",
                str(notification_id),
            )

        if not notification.is_read:
            notification.is_read = True
            notification.read_at = datetime.now(timezone.utc)

            await self.notification_repo.mark_read(notification)

        return NotificationRead.model_validate(notification)

    async def mark_all_read(
        self,
        user_id: UUID,
    ) -> int:
        return await self.notification_repo.mark_all_read(user_id)
