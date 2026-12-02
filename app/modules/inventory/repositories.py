from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.catalog.models import Product
from app.modules.inventory.models import InventoryTransaction


class InventoryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.db_session = session

    async def create(
        self,
        transaction: InventoryTransaction,
    ) -> InventoryTransaction:
        self.db_session.add(transaction)
        await self.db_session.flush()
        return transaction

    async def get_by_product(
        self,
        product_id: UUID,
        page: int,
        page_size: int,
    ) -> tuple[list[InventoryTransaction], int]:
        base = select(InventoryTransaction).where(
            InventoryTransaction.product_id == product_id
        )

        total = await self.db_session.scalar(
            select(func.count()).select_from(
                base.with_only_columns(
                    InventoryTransaction.id
                ).subquery()
            )
        )

        stmt = (
            base.order_by(InventoryTransaction.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        items = (await self.db_session.scalars(stmt)).all()

        return list(items), total or 0

    async def get_all(
        self,
        page: int,
        page_size: int,
    ) -> tuple[list[InventoryTransaction], int]:
        base = select(InventoryTransaction)

        total = await self.db_session.scalar(
            select(func.count()).select_from(
                base.with_only_columns(
                    InventoryTransaction.id
                ).subquery()
            )
        )

        stmt = (
            base.order_by(InventoryTransaction.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        items = (await self.db_session.scalars(stmt)).all()

        return list(items), total or 0

    async def get_low_stock(
        self,
        threshold: int,
    ) -> list[Product]:
        stmt = (
            select(Product)
            .where(
                Product.is_active.is_(True),
                Product.stock <= threshold,
            )
            .order_by(Product.stock.asc())
        )

        items = (await self.db_session.scalars(stmt)).all()

        return list(items)
