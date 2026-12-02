from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.wishlist.models import Wishlist


class WishlistRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.db_session = session

    async def create(self, wishlist: Wishlist) -> Wishlist:
        self.db_session.add(wishlist)
        await self.db_session.commit()
        await self.db_session.refresh(wishlist)
        return wishlist

    async def get_by_user_and_product(
        self,
        user_id: UUID,
        product_id: UUID,
    ) -> Wishlist | None:
        stmt = select(Wishlist).where(
            Wishlist.user_id == user_id,
            Wishlist.product_id == product_id,
        )
        return await self.db_session.scalar(stmt)

    async def get_by_user(
        self,
        user_id: UUID,
    ) -> tuple[list[Wishlist], int]:
        base = select(Wishlist).where(
            Wishlist.user_id == user_id
        )

        total = await self.db_session.scalar(
            select(func.count()).select_from(
                base.with_only_columns(Wishlist.id).subquery()
            )
        )

        stmt = base.order_by(Wishlist.created_at.desc())

        items = (await self.db_session.scalars(stmt)).all()

        return list(items), total or 0

    async def delete(self, wishlist: Wishlist) -> None:
        await self.db_session.delete(wishlist)
        await self.db_session.commit()
