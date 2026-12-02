
from uuid import UUID

from app.core.exceptions.errors import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.modules.catalog.repositories import ProductRepository
from app.modules.questions.models import (
    ProductQuestion,
    QuestionStatus,
)
from app.modules.questions.repositories import ProductQuestionRepository
from app.modules.questions.schemas import (
    ProductQuestionAnswer,
    ProductQuestionCreate,
    ProductQuestionList,
    ProductQuestionRead,
    ProductQuestionStatusUpdate,
)


class ProductQuestionService:
    def __init__(
        self,
        question_repo: ProductQuestionRepository,
        product_repo: ProductRepository,
    ) -> None:
        self.question_repo = question_repo
        self.product_repo = product_repo

    def _to_read(
        self,
        question: ProductQuestion,
    ) -> ProductQuestionRead:
        return ProductQuestionRead.model_validate(question)

    async def create_question(
        self,
        user_id: UUID,
        product_id: UUID,
        data: ProductQuestionCreate,
    ) -> ProductQuestionRead:
        product = await self.product_repo.get_by_id(product_id)

        if product is None:
            raise NotFoundError("Product", str(product_id))

        question = ProductQuestion(
            user_id=user_id,
            product_id=product_id,
            question=data.question,
            status=QuestionStatus.PENDING,
        )

        question = await self.question_repo.create(question)
        return self._to_read(question)

    async def answer_question(
        self,
        question_id: UUID,
        admin_id: UUID,
        data: ProductQuestionAnswer,
    ) -> ProductQuestionRead:
        question = await self.question_repo.get_by_id_for_update(
            question_id
        )

        if question is None:
            raise NotFoundError("Product question", str(question_id))

        if question.status == QuestionStatus.HIDDEN:
            raise ConflictError(
                "Cannot answer a hidden question",
                str(question_id),
            )

        question.answer = data.answer
        question.answered_by = admin_id
        question.status = QuestionStatus.ANSWERED

        question = await self.question_repo.save(question)
        return self._to_read(question)

    async def update_status(
        self,
        question_id: UUID,
        data: ProductQuestionStatusUpdate,
    ) -> ProductQuestionRead:
        question = await self.question_repo.get_by_id_for_update(
            question_id
        )

        if question is None:
            raise NotFoundError("Product question", str(question_id))

        question.status = data.status

        question = await self.question_repo.save(question)
        return self._to_read(question)

    async def delete_question(
        self,
        question_id: UUID,
        user_id: UUID,
        is_admin: bool = False,
    ) -> None:
        question = await self.question_repo.get_by_id_for_update(
            question_id
        )

        if question is None:
            raise NotFoundError("Product question", str(question_id))

        if not is_admin and question.user_id != user_id:
            raise ForbiddenError(
                "You cannot delete another customer's question."
            )

        await self.question_repo.delete(question)

    async def get_product_questions(
        self,
        product_id: UUID,
        page: int = 1,
        page_size: int = 10,
    ) -> ProductQuestionList:
        product = await self.product_repo.get_by_id(product_id)

        if product is None:
            raise NotFoundError("Product", str(product_id))

        questions, total = await self.question_repo.get_by_product(
            product_id,
            page,
            page_size,
        )

        return ProductQuestionList(
            items=[self._to_read(item) for item in questions],
            total=total,
            page=page,
            page_size=page_size,
        )

    async def get_my_questions(
        self,
        user_id: UUID,
        page: int = 1,
        page_size: int = 10,
    ) -> ProductQuestionList:
        questions, total = await self.question_repo.get_by_user(
            user_id,
            page,
            page_size,
        )

        return ProductQuestionList(
            items=[self._to_read(item) for item in questions],
            total=total,
            page=page,
            page_size=page_size,
        )

    async def get_all_questions(
        self,
        page: int = 1,
        page_size: int = 10,
        status: QuestionStatus | None = None,
    ) -> ProductQuestionList:
        questions, total = await self.question_repo.get_all(
            page,
            page_size,
            status,
        )

        return ProductQuestionList(
            items=[self._to_read(item) for item in questions],
            total=total,
            page=page,
            page_size=page_size,
        )
