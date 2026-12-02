
from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.catalog.repositories import ProductRepository
from app.modules.questions.repositories import ProductQuestionRepository
from app.modules.questions.services import ProductQuestionService


def get_product_question_service(
    session: SessionDep,
) -> ProductQuestionService:
    return ProductQuestionService(
        question_repo=ProductQuestionRepository(session),
        product_repo=ProductRepository(session),
    )


ProductQuestionServiceDep = Annotated[
    ProductQuestionService,
    Depends(get_product_question_service),
]
