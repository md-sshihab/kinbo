
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.reviews.models import Review, ReviewStatus


class ReviewRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def create(self, review: Review) -> Review:
        self.db_session.add(review)
        await self.db_session.commit()
        await self.db_session.refresh(review)
        return review

    async def get_by_id(self, review_id: UUID) -> Review | None:
        return await self.db_session.get(Review, review_id)

    async def get_by_id_for_update(
        self,
        review_id: UUID,
    ) -> Review | None:
        result = await self.db_session.execute(
            select(Review)
            .where(Review.id == review_id)
            .with_for_update()
        )
        return result.scalar_one_or_none()

    async def get_by_order_item_id(
        self,
        order_item_id: UUID,
    ) -> Review | None:
        result = await self.db_session.execute(
            select(Review).where(
                Review.order_item_id == order_item_id
            )
        )
        return result.scalar_one_or_none()

    async def get_by_user(
        self,
        user_id: UUID,
        page: int = 1,
        page_size: int = 10,
    ) -> tuple[list[Review], int]:
        base = select(Review).where(Review.user_id == user_id)

        total = await self.db_session.scalar(
            select(func.count()).select_from(
                base.with_only_columns(Review.id).subquery()
            )
        )

        result = await self.db_session.scalars(
            base.order_by(Review.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        return list(result.all()), total or 0

    async def get_by_product(
        self,
        product_id: UUID,
        page: int = 1,
        page_size: int = 10,
        status: ReviewStatus | None = ReviewStatus.APPROVED,
    ) -> tuple[list[Review], int]:
        base = select(Review).where(
            Review.product_id == product_id
        )

        if status is not None:
            base = base.where(Review.status == status)

        total = await self.db_session.scalar(
            select(func.count()).select_from(
                base.with_only_columns(Review.id).subquery()
            )
        )

        result = await self.db_session.scalars(
            base.order_by(Review.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        return list(result.all()), total or 0

    async def get_all(
        self,
        page: int = 1,
        page_size: int = 10,
        status: ReviewStatus | None = None,
    ) -> tuple[list[Review], int]:
        base = select(Review)

        if status is not None:
            base = base.where(Review.status == status)

        total = await self.db_session.scalar(
            select(func.count()).select_from(
                base.with_only_columns(Review.id).subquery()
            )
        )

        result = await self.db_session.scalars(
            base.order_by(Review.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        return list(result.all()), total or 0

    async def save(self, review: Review) -> Review:
        await self.db_session.commit()
        await self.db_session.refresh(review)
        return review

    async def delete(self, review: Review) -> None:
        await self.db_session.delete(review)
        await self.db_session.commit()
