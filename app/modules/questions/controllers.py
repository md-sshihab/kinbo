from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status

from app.modules.questions.dependencies import ProductQuestionServiceDep
from app.modules.questions.models import QuestionStatus
from app.modules.questions.schemas import (
    ProductQuestionAnswer,
    ProductQuestionCreate,
    ProductQuestionList,
    ProductQuestionRead,
    ProductQuestionStatusUpdate,
)
from app.modules.users.dependencies import CurrentUserDep, require_admin
from app.modules.users.models import Role

router = APIRouter(
    prefix="/questions",
    tags=["Product Questions"],
)


@router.post(
    "/product/{product_id}",
    response_model=ProductQuestionRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_question(
    product_id: UUID,
    data: ProductQuestionCreate,
    current_user: CurrentUserDep,
    service: ProductQuestionServiceDep,
) -> ProductQuestionRead:
    return await service.create_question(
        user_id=current_user.id,
        product_id=product_id,
        data=data,
    )


@router.get(
    "/my",
    response_model=ProductQuestionList,
    status_code=status.HTTP_200_OK,
)
async def get_my_questions(
    current_user: CurrentUserDep,
    service: ProductQuestionServiceDep,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
) -> ProductQuestionList:
    return await service.get_my_questions(
        user_id=current_user.id,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/product/{product_id}",
    response_model=ProductQuestionList,
    status_code=status.HTTP_200_OK,
)
async def get_product_questions(
    product_id: UUID,
    service: ProductQuestionServiceDep,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
) -> ProductQuestionList:
    return await service.get_product_questions(
        product_id=product_id,
        page=page,
        page_size=page_size,
    )


@router.get(
    "",
    response_model=ProductQuestionList,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
async def get_all_questions(
    service: ProductQuestionServiceDep,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
    question_status: QuestionStatus | None = Query(  # noqa: B008
        default=None,
        alias="status",
    ),
) -> ProductQuestionList:
    return await service.get_all_questions(
        page=page,
        page_size=page_size,
        status=question_status,
    )


@router.post(
    "/{question_id}/answer",
    response_model=ProductQuestionRead,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
async def answer_question(
    question_id: UUID,
    data: ProductQuestionAnswer,
    current_user: CurrentUserDep,
    service: ProductQuestionServiceDep,
) -> ProductQuestionRead:
    return await service.answer_question(
        question_id=question_id,
        admin_id=current_user.id,
        data=data,
    )


@router.patch(
    "/{question_id}/status",
    response_model=ProductQuestionRead,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
async def update_question_status(
    question_id: UUID,
    data: ProductQuestionStatusUpdate,
    service: ProductQuestionServiceDep,
) -> ProductQuestionRead:
    return await service.update_status(
        question_id=question_id,
        data=data,
    )


@router.delete(
    "/{question_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_question(
    question_id: UUID,
    current_user: CurrentUserDep,
    service: ProductQuestionServiceDep,
) -> Response:
    await service.delete_question(
        question_id=question_id,
        user_id=current_user.id,
        is_admin=current_user.role == Role.ADMIN,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
