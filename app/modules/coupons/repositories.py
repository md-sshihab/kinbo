from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.coupons.models import Coupon, CouponUsage


class CouponRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.db_session = session

    async def create(self, coupon: Coupon) -> Coupon:
        self.db_session.add(coupon)
        await self.db_session.commit()
        await self.db_session.refresh(coupon)
        return coupon

    async def get_by_id(self, coupon_id: UUID) -> Coupon | None:
        stmt = select(Coupon).where(Coupon.id == coupon_id)
        return await self.db_session.scalar(stmt)

    async def get_by_id_for_update(
        self,
        coupon_id: UUID,
    ) -> Coupon | None:
        stmt = (
            select(Coupon)
            .where(Coupon.id == coupon_id)
            .with_for_update()
        )
        return await self.db_session.scalar(stmt)

    async def get_by_code(self, code: str) -> Coupon | None:
        stmt = select(Coupon).where(Coupon.code == code)
        return await self.db_session.scalar(stmt)

    async def get_by_code_for_update(
        self,
        code: str,
    ) -> Coupon | None:
        stmt = (
            select(Coupon)
            .where(Coupon.code == code)
            .with_for_update()
        )
        return await self.db_session.scalar(stmt)

    async def get_all(
        self,
        page: int,
        page_size: int,
    ) -> tuple[list[Coupon], int]:
        base = select(Coupon)

        total = await self.db_session.scalar(
            select(func.count()).select_from(
                base.with_only_columns(Coupon.id).subquery()
            )
        )

        stmt = (
            base.order_by(Coupon.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        items = (await self.db_session.scalars(stmt)).all()

        return list(items), total or 0

    async def get_user_usage_count(
        self,
        coupon_id: UUID,
        user_id: UUID,
    ) -> int:
        stmt = (
            select(func.count())
            .select_from(CouponUsage)
            .where(
                CouponUsage.coupon_id == coupon_id,
                CouponUsage.user_id == user_id,
            )
        )
        return await self.db_session.scalar(stmt) or 0

    async def create_usage(self, usage: CouponUsage) -> CouponUsage:
        self.db_session.add(usage)
        await self.db_session.flush()
        return usage

    async def save(self, coupon: Coupon) -> Coupon:
        await self.db_session.commit()
        await self.db_session.refresh(coupon)
        return coupon

    async def delete(self, coupon: Coupon) -> None:
        await self.db_session.delete(coupon)
        await self.db_session.commit()
