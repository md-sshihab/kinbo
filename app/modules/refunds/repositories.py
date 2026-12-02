from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.refunds.models import Refund, RefundStatus


class RefundRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def create(self, refund: Refund) -> Refund:
        self.db_session.add(refund)
        await self.db_session.flush()
        await self.db_session.refresh(refund)
        return refund

    async def get_by_id(
        self,
        refund_id: UUID,
    ) -> Refund | None:
        stmt = select(Refund).where(Refund.id == refund_id)
        return await self.db_session.scalar(stmt)

    async def get_by_id_for_update(
        self,
        refund_id: UUID,
    ) -> Refund | None:
        stmt = (
            select(Refund)
            .where(Refund.id == refund_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return await self.db_session.scalar(stmt)

    async def get_by_payment_id(
        self,
        payment_id: UUID,
    ) -> list[Refund]:
        stmt = (
            select(Refund)
            .where(Refund.payment_id == payment_id)
            .order_by(Refund.created_at.desc())
        )
        result = await self.db_session.scalars(stmt)
        return list(result.all())

    async def get_total_refunded(
        self,
        payment_id: UUID,
    ) -> Decimal:
        stmt = (
            select(func.coalesce(func.sum(Refund.amount), 0))
            .where(
                Refund.payment_id == payment_id,
                Refund.status.in_(
                    [
                        RefundStatus.PENDING,
                        RefundStatus.PROCESSING,
                        RefundStatus.COMPLETED,
                    ]
                ),
            )
        )
        return await self.db_session.scalar(stmt)


    async def get_total_completed(
        self,
        payment_id: UUID,
    ) -> Decimal:
        stmt = (
            select(func.coalesce(func.sum(Refund.amount), 0))
            .where(
                Refund.payment_id == payment_id,
                Refund.status == RefundStatus.COMPLETED,
            )
        )
        return await self.db_session.scalar(stmt)



    async def get_all(
        self,
        page: int = 1,
        page_size: int = 10,
    ) -> tuple[list[Refund], int]:
        stmt = (
            select(Refund)
            .order_by(Refund.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        count_stmt = select(func.count()).select_from(Refund)

        refunds = await self.db_session.scalars(stmt)
        total = await self.db_session.scalar(count_stmt)

        return list(refunds.all()), total or 0

    async def save(self, refund: Refund) -> Refund:
        await self.db_session.flush()
        return refund
