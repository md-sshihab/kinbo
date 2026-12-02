
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.media.models import ProductImage


class ProductImageRepository:
    def __init__(self, db_session: AsyncSession) -> None:
        self.db_session = db_session

    async def create(
        self,
        image: ProductImage,
    ) -> ProductImage:
        self.db_session.add(image)
        await self.db_session.flush()
        await self.db_session.refresh(image)
        return image

    async def get_by_id(
        self,
        image_id: uuid.UUID,
    ) -> ProductImage | None:
        stmt = select(ProductImage).where(
            ProductImage.id == image_id
        )
        return await self.db_session.scalar(stmt)

    async def get_by_product(
        self,
        product_id: uuid.UUID,
    ) -> list[ProductImage]:
        stmt = (
            select(ProductImage)
            .where(ProductImage.product_id == product_id)
            .order_by(
                ProductImage.sort_order,
                ProductImage.created_at,
            )
        )
        result = await self.db_session.scalars(stmt)
        return list(result.all())

    async def get_primary(
        self,
        product_id: uuid.UUID,
    ) -> ProductImage | None:
        stmt = select(ProductImage).where(
            ProductImage.product_id == product_id,
            ProductImage.is_primary.is_(True),
        )
        return await self.db_session.scalar(stmt)

    async def save(
        self,
        image: ProductImage,
    ) -> ProductImage:
        await self.db_session.flush()
        await self.db_session.refresh(image)
        return image

    async def delete(
        self,
        image: ProductImage,
    ) -> None:
        await self.db_session.delete(image)
        await self.db_session.flush()
