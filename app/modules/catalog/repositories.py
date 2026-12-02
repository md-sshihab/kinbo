
from uuid import UUID

from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.catalog.models import Product
from app.modules.catalog.schemas import ProductFilters, SortOption
from app.modules.reviews.models import Review, ReviewStatus
from app.modules.brands.models import Brand
from app.modules.categories.models import Category
from sqlalchemy.orm import selectinload


SORTS = {
    SortOption.NEWEST: Product.created_at.desc(),
    SortOption.PRICE_ASC: Product.price.asc(),
    SortOption.PRICE_DESC: Product.price.desc(),
    SortOption.NAME: Product.name.asc(),
}


class ProductRepository:
    """All SQL operations for products live here."""

    def __init__(self, session: AsyncSession) -> None:
        self.db_session = session

    async def add(self, product: Product) -> Product:
        self.db_session.add(product)
        return await self.save(product)

    async def save(self, product: Product) -> Product:
        await self.db_session.flush()
        await self.db_session.refresh(product)
        return product

    async def get_by_slug(self, slug: str) -> Product | None:
        stmt = (
            select(Product)
            .options(selectinload(Product.images))
            .where(
                Product.slug == slug,
                Product.is_active.is_(True),
            )
        )
        return await self.db_session.scalar(stmt)

    async def get_by_id(self, product_id: UUID) -> Product | None:
        stmt = select(Product).where(
            Product.id == product_id,
            Product.is_active.is_(True),
        )
        return await self.db_session.scalar(stmt)

    async def get_by_id_for_stock(
        self,
        product_id: UUID,
    ) -> Product | None:
        stmt = select(Product).where(
            Product.id == product_id,
        )
        return await self.db_session.scalar(stmt)

    async def get_by_id_for_stock_for_update(
        self,
        product_id: UUID,
    ) -> Product | None:
        stmt = (
            select(Product)
            .where(Product.id == product_id)
            .with_for_update()
        )
        return await self.db_session.scalar(stmt)

    async def get_by_id_for_update(
        self,
        product_id: UUID,
    ) -> Product | None:
        stmt = (
            select(Product)
            .where(
                Product.id == product_id,
                Product.is_active.is_(True),
            )
            .with_for_update(of=Product)
        )
        return await self.db_session.scalar(stmt)

    async def exists_by_slug(self, slug: str) -> bool:
        stmt = select(Product.id).where(
            Product.slug == slug,
            Product.is_active.is_(True),
        )
        return await self.db_session.scalar(stmt) is not None

    def _filtered(
        self, f: ProductFilters
    ) -> Select[tuple[Product]]:
        stmt = select(Product).where(Product.is_active.is_(True))

        if f.q:
            pattern = f"%{f.q}%"
            stmt = stmt.where(
                or_(
                    Product.name.ilike(pattern),
                    Product.description.ilike(pattern),
                    Product.brand.has(Brand.name.ilike(pattern)),
                    Product.category.has(Category.name.ilike(pattern)),
                )
            )

        if f.category_id:
            stmt = stmt.where(Product.category_id == f.category_id)

        if f.brand_id:
            stmt = stmt.where(Product.brand_id == f.brand_id)

        if f.min_price is not None:
            stmt = stmt.where(Product.price >= f.min_price)

        if f.max_price is not None:
            stmt = stmt.where(Product.price <= f.max_price)

        if f.in_stock is True:
            stmt = stmt.where(Product.stock > 0)
        elif f.in_stock is False:
            stmt = stmt.where(Product.stock == 0)

        return stmt

    async def search(
        self, f: ProductFilters
    ) -> tuple[list[Product], int]:
        base = self._filtered(f)

        total = await self.db_session.scalar(
            select(func.count()).select_from(base.subquery())
        )

        stmt = (
            base.order_by(SORTS[f.sort], Product.id)
            .offset((f.page - 1) * f.page_size)
            .limit(f.page_size)
        )

        items = (
            await self.db_session.scalars(
                stmt.options(selectinload(Product.images))
            )
        ).all()

        return list(items), total or 0

    async def get_rating_stats(
        self,
        product_ids: list[UUID],
    ) -> dict[UUID, tuple[float, int]]:
        if not product_ids:
            return {}

        stmt = (
            select(
                Review.product_id,
                func.avg(Review.rating),
                func.count(Review.id),
            )
            .where(
                Review.product_id.in_(product_ids),
                Review.status == ReviewStatus.APPROVED,
            )
            .group_by(Review.product_id)
        )

        rows = (await self.db_session.execute(stmt)).all()

        return {
            product_id: (float(avg_rating), review_count)
            for product_id, avg_rating, review_count in rows
        }
