
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.deliveries.models import (
    Delivery,
    DeliveryTrackingEvent,
)


class DeliveryRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def create(
        self,
        delivery: Delivery,
    ) -> Delivery:
        self.db_session.add(delivery)
        await self.db_session.flush()
        await self.db_session.refresh(delivery)
        return delivery

    async def get_by_id(
        self,
        delivery_id: UUID,
    ) -> Delivery | None:
        stmt = select(Delivery).where(
            Delivery.id == delivery_id
        )
        return await self.db_session.scalar(stmt)

    async def get_by_id_for_update(
        self,
        delivery_id: UUID,
    ) -> Delivery | None:
        stmt = (
            select(Delivery)
            .where(Delivery.id == delivery_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return await self.db_session.scalar(stmt)

    async def get_by_order_id(
        self,
        order_id: UUID,
    ) -> Delivery | None:
        stmt = select(Delivery).where(
            Delivery.order_id == order_id
        )
        return await self.db_session.scalar(stmt)

    async def get_by_user(
        self,
        user_id: UUID,
        page: int = 1,
        page_size: int = 10,
    ) -> tuple[list[Delivery], int]:
        base = (
            select(Delivery)
            .join(Delivery.order)
            .where(
                Delivery.order.has(user_id=user_id)
            )
        )

        total = await self.db_session.scalar(
            select(func.count()).select_from(
                base.with_only_columns(Delivery.id).subquery()
            )
        )

        stmt = (
            base
            .order_by(Delivery.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        result = await self.db_session.scalars(stmt)

        return list(result.all()), total or 0

    async def get_all(
        self,
        page: int = 1,
        page_size: int = 10,
    ) -> tuple[list[Delivery], int]:
        stmt = (
            select(Delivery)
            .order_by(Delivery.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        count_stmt = select(func.count()).select_from(Delivery)

        result = await self.db_session.scalars(stmt)
        total = await self.db_session.scalar(count_stmt)

        return list(result.all()), total or 0

    async def save(
        self,
        delivery: Delivery,
    ) -> Delivery:
        await self.db_session.flush()
        await self.db_session.refresh(delivery)
        return delivery


    async def create_tracking_event(
        self,
        event: DeliveryTrackingEvent,
    ) -> DeliveryTrackingEvent:
        self.db_session.add(event)
        await self.db_session.flush()
        await self.db_session.refresh(event)
        return event

    async def get_tracking_history(
        self,
        delivery_id: UUID,
    ) -> list[DeliveryTrackingEvent]:
        stmt = (
            select(DeliveryTrackingEvent)
            .where(
                DeliveryTrackingEvent.delivery_id == delivery_id
            )
            .order_by(
                DeliveryTrackingEvent.created_at.asc()
            )
        )

        result = await self.db_session.scalars(stmt)
        return list(result.all())
