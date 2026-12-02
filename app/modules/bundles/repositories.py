from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.bundles.models import (
    BundleItem,
    ProductBundle,
)


class ProductBundleRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.db_session = session

    async def create(self, bundle: ProductBundle) -> ProductBundle:
        self.db_session.add(bundle)
        await self.db_session.flush()
        return bundle

    async def get_by_id(
        self,
        bundle_id: UUID,
    ) -> ProductBundle | None:
        stmt = (
            select(ProductBundle)
            .options(
                selectinload(ProductBundle.items)
                .selectinload(BundleItem.product)
            )
            .where(ProductBundle.id == bundle_id)
        )
        return await self.db_session.scalar(stmt)


    async def get_by_id_for_update(
        self,
        bundle_id: UUID,
    ) -> ProductBundle | None:
        stmt = (
            select(ProductBundle)
            .where(ProductBundle.id == bundle_id)
            .options(
                selectinload(ProductBundle.items)
                .selectinload(BundleItem.product)
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return await self.db_session.scalar(stmt)

    async def get_all(
        self,
        page: int,
        page_size: int,
        active_only: bool = False,
    ) -> tuple[list[ProductBundle], int]:
        base = select(ProductBundle)

        if active_only:
            base = base.where(ProductBundle.is_active.is_(True))

        total = await self.db_session.scalar(
            select(func.count()).select_from(
                base.with_only_columns(ProductBundle.id).subquery()
            )
        )

        stmt = (
            base.options(
                selectinload(ProductBundle.items)
                .selectinload(BundleItem.product)
            )
            .order_by(ProductBundle.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        items = (await self.db_session.scalars(stmt)).all()

        return list(items), total or 0


    async def save(self, bundle: ProductBundle) -> ProductBundle:
        await self.db_session.flush()
        await self.db_session.refresh(bundle)
        return bundle

    async def delete(self, bundle: ProductBundle) -> None:
        await self.db_session.delete(bundle)
        await self.db_session.flush()
