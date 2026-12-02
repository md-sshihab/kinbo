from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.catalog.models import Product
from app.modules.recently_viewed.models import RecentlyViewedProduct


class RecentlyViewedRepository:
    def __init__(self, session: AsyncSession):
        self.db_session = session

    async def get_by_user_and_product(
        self,
        user_id: UUID,
        product_id: UUID,
    ) -> RecentlyViewedProduct | None:
        stmt = select(RecentlyViewedProduct).where(
            RecentlyViewedProduct.user_id == user_id,
            RecentlyViewedProduct.product_id == product_id,
        )

        result = await self.db_session.scalars(stmt)

        return result.first()

    async def create(
        self,
        data: dict,
    ) -> RecentlyViewedProduct:
        viewed_product = RecentlyViewedProduct(**data)

        self.db_session.add(viewed_product)
        await self.db_session.flush()
        await self.db_session.refresh(viewed_product)

        return viewed_product

    async def save(
        self,
        viewed_product: RecentlyViewedProduct,
    ) -> RecentlyViewedProduct:
        await self.db_session.flush()
        await self.db_session.refresh(viewed_product)

        return viewed_product

    async def get_by_user(
        self,
        user_id: UUID,
        limit: int = 20,
    ) -> list[RecentlyViewedProduct]:
        stmt = (
            select(RecentlyViewedProduct)
            .options(
                selectinload(
                    RecentlyViewedProduct.product
                ).selectinload(Product.images)
            )
            .where(
                RecentlyViewedProduct.user_id == user_id
            )
            .order_by(
                RecentlyViewedProduct.viewed_at.desc()
            )
            .limit(limit)
        )

        result = await self.db_session.scalars(stmt)

        return list(result.all())

    async def clear_by_user(
        self,
        user_id: UUID,
    ) -> None:
        stmt = delete(RecentlyViewedProduct).where(
            RecentlyViewedProduct.user_id == user_id
        )

        await self.db_session.execute(stmt)
        await self.db_session.flush()
