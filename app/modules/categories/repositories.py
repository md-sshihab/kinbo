from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.categories.models import Category
from app.modules.catalog.models import Product


class CategoryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.db_session = session

    async def create(self, category: Category) -> Category:
        self.db_session.add(category)
        await self.db_session.flush()
        await self.db_session.refresh(category)
        return category

    async def get_by_id(self, category_id: UUID) -> Category | None:
        stmt = select(Category).where(Category.id == category_id)
        return await self.db_session.scalar(stmt)

    async def get_by_slug(self, slug: str) -> Category | None:
        stmt = select(Category).where(Category.slug == slug)
        return await self.db_session.scalar(stmt)

    async def exists_by_name(self, name: str) -> bool:
        stmt = select(Category.id).where(
            func.lower(Category.name) == name.lower()
        )
        return await self.db_session.scalar(stmt) is not None

    async def exists_by_slug(self, slug: str) -> bool:
        stmt = select(Category.id).where(Category.slug == slug)
        return await self.db_session.scalar(stmt) is not None

    async def list_all(self) -> list[Category]:
        stmt = select(Category).order_by(Category.name.asc())
        return list((await self.db_session.scalars(stmt)).all())

    async def save(self, category: Category) -> Category:
        await self.db_session.flush()
        await self.db_session.refresh(category)
        return category

    async def has_products(self, category_id: UUID) -> bool:
        stmt = select(Product.id).where(
            Product.category_id == category_id
        ).limit(1)
        return await self.db_session.scalar(stmt) is not None

    async def delete(self, category: Category) -> None:
        await self.db_session.delete(category)
        await self.db_session.flush()
