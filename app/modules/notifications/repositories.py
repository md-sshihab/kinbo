
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.notifications.models import Notification


class NotificationRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def create(
        self,
        notification: Notification,
    ) -> Notification:
        self.db_session.add(notification)
        await self.db_session.flush()
        await self.db_session.refresh(notification)
        return notification

    async def get_by_id(
        self,
        notification_id: UUID,
    ) -> Notification | None:
        stmt = select(Notification).where(
            Notification.id == notification_id
        )
        return await self.db_session.scalar(stmt)

    async def get_by_id_for_update(
        self,
        notification_id: UUID,
    ) -> Notification | None:
        stmt = (
            select(Notification)
            .where(Notification.id == notification_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return await self.db_session.scalar(stmt)

    async def get_by_user(
        self,
        user_id: UUID,
        page: int = 1,
        page_size: int = 10,
    ) -> tuple[list[Notification], int, int]:
        base = select(Notification).where(
            Notification.user_id == user_id
        )

        total = await self.db_session.scalar(
            select(func.count()).select_from(
                base.with_only_columns(Notification.id).subquery()
            )
        )

        unread_count = await self.db_session.scalar(
            select(func.count()).where(
                Notification.user_id == user_id,
                Notification.is_read.is_(False),
            )
        )

        stmt = (
            base
            .order_by(Notification.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        result = await self.db_session.scalars(stmt)

        return (
            list(result.all()),
            total or 0,
            unread_count or 0,
        )

    async def mark_read(
        self,
        notification: Notification,
    ) -> Notification:
        await self.db_session.flush()
        await self.db_session.refresh(notification)
        return notification

    async def mark_all_read(
        self,
        user_id: UUID,
    ) -> int:
        stmt = (
            select(Notification)
            .where(
                Notification.user_id == user_id,
                Notification.is_read.is_(False),
            )
            .with_for_update()
        )

        result = await self.db_session.scalars(stmt)
        notifications = list(result.all())

        from datetime import datetime, timezone

        now = datetime.now(timezone.utc)

        for notification in notifications:
            notification.is_read = True
            notification.read_at = now

        await self.db_session.flush()

        return len(notifications)
