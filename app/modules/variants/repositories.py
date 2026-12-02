
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.variants.models import ProductVariant


class ProductVariantRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def create(self, variant: ProductVariant) -> ProductVariant:
        self.db_session.add(variant)
        await self.db_session.flush()
        await self.db_session.refresh(variant)
        return variant

    async def get_by_id(
        self,
        variant_id: uuid.UUID,
    ) -> ProductVariant | None:
        stmt = select(ProductVariant).where(
            ProductVariant.id == variant_id
        )
        return await self.db_session.scalar(stmt)

    async def get_by_id_for_update(
        self,
        variant_id: uuid.UUID,
    ) -> ProductVariant | None:
        stmt = (
            select(ProductVariant)
            .where(ProductVariant.id == variant_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return await self.db_session.scalar(stmt)

    async def get_by_product(
        self,
        product_id: uuid.UUID,
    ) -> list[ProductVariant]:
        stmt = (
            select(ProductVariant)
            .where(ProductVariant.product_id == product_id)
            .order_by(ProductVariant.created_at.desc())
        )
        result = await self.db_session.scalars(stmt)
        return list(result.all())

    async def save(self, variant: ProductVariant) -> ProductVariant:
        await self.db_session.flush()
        await self.db_session.refresh(variant)
        return variant

    async def delete(self, variant: ProductVariant) -> None:
        await self.db_session.delete(variant)
        await self.db_session.flush()
