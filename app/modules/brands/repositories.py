from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.brands.models import Brand
from app.modules.catalog.models import Product
from uuid import UUID


class BrandRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.db_session = session

    async def create(self, brand: Brand) -> Brand:
        self.db_session.add(brand)
        await self.db_session.flush()
        await self.db_session.refresh(brand)
        return brand

    async def get_by_id(self, brand_id):
        stmt = select(Brand).where(Brand.id == brand_id)
        return await self.db_session.scalar(stmt)

    async def exists_by_name(self, name: str) -> bool:
        stmt = select(Brand.id).where(
            func.lower(Brand.name) == name.lower()
        )
        return await self.db_session.scalar(stmt) is not None

    async def exists_by_slug(self, slug: str) -> bool:
        stmt = select(Brand.id).where(Brand.slug == slug)
        return await self.db_session.scalar(stmt) is not None

    async def list_all(self) -> list[Brand]:
        stmt = select(Brand).order_by(Brand.name.asc())
        return list((await self.db_session.scalars(stmt)).all())

    async def save(self, brand: Brand) -> Brand:
        await self.db_session.flush()
        await self.db_session.refresh(brand)
        return brand

    async def has_products(self, brand_id: UUID) -> bool:
        stmt = select(Product.id).where(
            Product.brand_id == brand_id
        ).limit(1)
        return await self.db_session.scalar(stmt) is not None

    async def delete(self, brand: Brand) -> None:
        await self.db_session.delete(brand)
        await self.db_session.flush()
