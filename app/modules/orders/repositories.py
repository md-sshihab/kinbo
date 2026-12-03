from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.orders.models import Order, OrderItem


class OrderRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.db_session = session

    async def create(self, order: Order) -> Order:
        self.db_session.add(order)
        await self.db_session.flush()
        return order

    async def get_by_id(self, order_id: UUID) -> Order | None:
        stmt = (
            select(Order).where(Order.id == order_id).options(selectinload(Order.items))
        )
        return await self.db_session.scalar(stmt)

    async def get_order_item_with_order(
        self,
        order_item_id: UUID,
    ) -> OrderItem | None:
        stmt = (
            select(OrderItem)
            .where(OrderItem.id == order_item_id)
            .options(selectinload(OrderItem.order))
        )
        return await self.db_session.scalar(stmt)

    async def get_by_id_for_update(
        self,
        order_id: UUID,
    ) -> Order | None:
        stmt = (
            select(Order)
            .where(Order.id == order_id)
            .options(selectinload(Order.items))
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return await self.db_session.scalar(stmt)

    async def get_by_id_for_user(
        self,
        order_id: UUID,
        user_id: UUID,
    ) -> Order | None:
        stmt = (
            select(Order)
            .where(
                Order.id == order_id,
                Order.user_id == user_id,
            )
            .options(selectinload(Order.items))
        )
        return await self.db_session.scalar(stmt)

    async def get_by_user(
        self,
        user_id: UUID,
        page: int,
        page_size: int,
    ) -> tuple[list[Order], int]:
        base = select(Order).where(Order.user_id == user_id)

        total = await self.db_session.scalar(
            select(func.count()).select_from(
                base.with_only_columns(Order.id).subquery()
            )
        )

        stmt = (
            base.options(selectinload(Order.items))
            .order_by(Order.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        result = await self.db_session.scalars(stmt)

        return list(result.all()), total or 0

    async def get_all(
        self,
        page: int,
        page_size: int,
    ) -> tuple[list[Order], int]:
        base = select(Order)

        total = await self.db_session.scalar(
            select(func.count()).select_from(
                base.with_only_columns(Order.id).subquery()
            )
        )

        stmt = (
            base.options(selectinload(Order.items))
            .order_by(Order.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        result = await self.db_session.scalars(stmt)

        return list(result.all()), total or 0

    async def get_recent(self, limit: int = 5) -> list[Order]:
        stmt = (
            select(Order)
            .options(selectinload(Order.items))
            .order_by(Order.created_at.desc())
            .limit(limit)
        )

        result = await self.db_session.scalars(stmt)
        return list(result.all())

    async def save(self, order: Order) -> Order:
        await self.db_session.flush()
        return order

    async def get_order_item(
        self,
        order_id: UUID,
        product_id: UUID,
    ) -> OrderItem | None:
        stmt = select(OrderItem).where(
            OrderItem.order_id == order_id,
            OrderItem.product_id == product_id,
        )
        return await self.db_session.scalar(stmt)
