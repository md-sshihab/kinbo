
from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.orders.repositories import OrderRepository
from app.modules.reviews.repositories import ReviewRepository
from app.modules.reviews.services import ReviewService


def get_review_service(session: SessionDep) -> ReviewService:
    return ReviewService(
        review_repo=ReviewRepository(session),
        order_repo=OrderRepository(session),
    )


ReviewServiceDep = Annotated[
    ReviewService,
    Depends(get_review_service),
]
