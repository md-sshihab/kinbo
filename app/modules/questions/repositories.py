
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.questions.models import (
    ProductQuestion,
    QuestionStatus,
)


class ProductQuestionRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def create(
        self,
        question: ProductQuestion,
    ) -> ProductQuestion:
        self.db_session.add(question)
        await self.db_session.flush()
        await self.db_session.refresh(question)
        return question

    async def get_by_id(
        self,
        question_id: UUID,
    ) -> ProductQuestion | None:
        return await self.db_session.get(
            ProductQuestion,
            question_id,
        )

    async def get_by_id_for_update(
        self,
        question_id: UUID,
    ) -> ProductQuestion | None:
        result = await self.db_session.execute(
            select(ProductQuestion)
            .where(ProductQuestion.id == question_id)
            .with_for_update()
        )
        return result.scalar_one_or_none()

    async def get_by_product(
        self,
        product_id: UUID,
        page: int = 1,
        page_size: int = 10,
        status: QuestionStatus | None = QuestionStatus.ANSWERED,
    ) -> tuple[list[ProductQuestion], int]:
        base = select(ProductQuestion).where(
            ProductQuestion.product_id == product_id
        )

        if status is not None:
            base = base.where(ProductQuestion.status == status)

        total = await self.db_session.scalar(
            select(func.count()).select_from(
                base.with_only_columns(
                    ProductQuestion.id
                ).subquery()
            )
        )

        result = await self.db_session.scalars(
            base.order_by(ProductQuestion.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        return list(result.all()), total or 0

    async def get_by_user(
        self,
        user_id: UUID,
        page: int = 1,
        page_size: int = 10,
    ) -> tuple[list[ProductQuestion], int]:
        base = select(ProductQuestion).where(
            ProductQuestion.user_id == user_id
        )

        total = await self.db_session.scalar(
            select(func.count()).select_from(
                base.with_only_columns(
                    ProductQuestion.id
                ).subquery()
            )
        )

        result = await self.db_session.scalars(
            base.order_by(ProductQuestion.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        return list(result.all()), total or 0

    async def get_all(
        self,
        page: int = 1,
        page_size: int = 10,
        status: QuestionStatus | None = None,
    ) -> tuple[list[ProductQuestion], int]:
        base = select(ProductQuestion)

        if status is not None:
            base = base.where(ProductQuestion.status == status)

        total = await self.db_session.scalar(
            select(func.count()).select_from(
                base.with_only_columns(
                    ProductQuestion.id
                ).subquery()
            )
        )

        result = await self.db_session.scalars(
            base.order_by(ProductQuestion.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        return list(result.all()), total or 0

    async def save(
        self,
        question: ProductQuestion,
    ) -> ProductQuestion:
        await self.db_session.flush()
        await self.db_session.refresh(question)
        return question

    async def delete(
        self,
        question: ProductQuestion,
    ) -> None:
        await self.db_session.delete(question)
        await self.db_session.flush()
