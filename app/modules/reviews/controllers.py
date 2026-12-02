
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status

from app.modules.reviews.dependencies import ReviewServiceDep
from app.modules.reviews.models import ReviewStatus
from app.modules.reviews.schemas import (
    ReviewCreate,
    ReviewList,
    ReviewRead,
    ReviewStatusUpdate,
    ReviewUpdate,
)
from app.modules.users.dependencies import CurrentUserDep, require_admin
from app.modules.users.dependencies import AdminDep, CurrentUserDep
from app.modules.users.dependencies import CurrentUserDep
from app.modules.users.models import Role


router = APIRouter(
    prefix="/reviews",
    tags=["Reviews"],
)


@router.post(
    "",
    response_model=ReviewRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_review(
    data: ReviewCreate,
    current_user: CurrentUserDep,
    service: ReviewServiceDep,
) -> ReviewRead:
    return await service.create_review(
        user_id=current_user.id,
        data=data,
    )


@router.get(
    "/my",
    response_model=ReviewList,
    status_code=status.HTTP_200_OK,
)
async def get_my_reviews(
    current_user: CurrentUserDep,
    service: ReviewServiceDep,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
) -> ReviewList:
    return await service.get_my_reviews(
        user_id=current_user.id,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/product/{product_id}",
    response_model=ReviewList,
    status_code=status.HTTP_200_OK,
)
async def get_product_reviews(
    product_id: UUID,
    service: ReviewServiceDep,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
) -> ReviewList:
    return await service.get_product_reviews(
        product_id=product_id,
        page=page,
        page_size=page_size,
    )


@router.get(
    "",
    response_model=ReviewList,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
async def get_all_reviews(
    service: ReviewServiceDep,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
    review_status: ReviewStatus | None = Query(default=None, alias="status"),
) -> ReviewList:
    return await service.get_all_reviews(
        page=page,
        page_size=page_size,
        status=review_status,
    )


@router.get(
    "/{review_id}",
    response_model=ReviewRead,
    status_code=status.HTTP_200_OK,
)
async def get_review(
    review_id: UUID,
    service: ReviewServiceDep,
) -> ReviewRead:
    return await service.get_review(review_id)


@router.patch(
    "/{review_id}",
    response_model=ReviewRead,
    status_code=status.HTTP_200_OK,
)
async def update_review(
    review_id: UUID,
    data: ReviewUpdate,
    current_user: CurrentUserDep,
    service: ReviewServiceDep,
) -> ReviewRead:
    return await service.update_review(
        review_id=review_id,
        user_id=current_user.id,
        data=data,
    )


@router.delete(
    "/{review_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_review(
    review_id: UUID,
    current_user: CurrentUserDep,
    service: ReviewServiceDep,
) -> Response:
    await service.delete_review(
        review_id=review_id,
        user_id=current_user.id,
        is_admin=current_user.role == Role.ADMIN,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch(
    "/{review_id}/moderate",
    response_model=ReviewRead,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
async def moderate_review(
    review_id: UUID,
    data: ReviewStatusUpdate,
    service: ReviewServiceDep,
) -> ReviewRead:
    return await service.moderate_review(
        review_id=review_id,
        data=data,
    )
