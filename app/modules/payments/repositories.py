
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.payments.models import Payment


class PaymentRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def create(self, payment: Payment) -> Payment:
        self.db_session.add(payment)
        await self.db_session.flush()
        return payment

    async def get_by_id(self, payment_id: UUID) -> Payment | None:
        stmt = select(Payment).where(Payment.id == payment_id)
        return await self.db_session.scalar(stmt)

    async def get_by_id_for_update(
        self,
        payment_id: UUID,
    ) -> Payment | None:
        stmt = (
            select(Payment)
            .where(Payment.id == payment_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return await self.db_session.scalar(stmt)

    async def get_by_order_id(
        self,
        order_id: UUID,
    ) -> Payment | None:
        stmt = select(Payment).where(Payment.order_id == order_id)
        return await self.db_session.scalar(stmt)

    async def get_by_order_id_for_update(
        self,
        order_id: UUID,
    ) -> Payment | None:
        stmt = (
            select(Payment)
            .where(Payment.order_id == order_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return await self.db_session.scalar(stmt)


    async def get_all(
        self,
        page: int,
        page_size: int,
    ) -> tuple[list[Payment], int]:
        from sqlalchemy import func

        total = await self.db_session.scalar(
            select(func.count()).select_from(Payment)
        )

        stmt = (
            select(Payment)
            .order_by(Payment.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        result = await self.db_session.scalars(stmt)

        return list(result.all()), total or 0

    async def save(self, payment: Payment) -> Payment:
        await self.db_session.flush()
        return payment
