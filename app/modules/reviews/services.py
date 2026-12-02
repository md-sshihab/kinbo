
from uuid import UUID

from app.core.exceptions.errors import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.modules.orders.models import OrderStatus
from app.modules.orders.repositories import OrderRepository
from app.modules.reviews.models import Review, ReviewStatus
from app.modules.reviews.repositories import ReviewRepository
from app.modules.reviews.schemas import (
    ReviewCreate,
    ReviewList,
    ReviewRead,
    ReviewStatusUpdate,
    ReviewUpdate,
)


class ReviewService:
    def __init__(
        self,
        review_repo: ReviewRepository,
        order_repo: OrderRepository,
    ) -> None:
        self.review_repo = review_repo
        self.order_repo = order_repo

    def _to_read(self, review: Review) -> ReviewRead:
        return ReviewRead.model_validate(review)

    async def create_review(
        self,
        user_id: UUID,
        data: ReviewCreate,
    ) -> ReviewRead:
        order_item = await self.order_repo.get_order_item_with_order(
            data.order_item_id
        )

        if order_item is None:
            raise NotFoundError("Order item", str(data.order_item_id))

        if order_item.order.user_id != user_id:
            raise ForbiddenError(
                "You cannot review another customer's order item."
            )

        if order_item.order.status != OrderStatus.DELIVERED:
            raise ConflictError(
                "Review requires a delivered order",
                str(data.order_item_id),
            )

        existing = await self.review_repo.get_by_order_item_id(
            data.order_item_id
        )

        if existing is not None:
            raise ConflictError("Review", str(data.order_item_id))

        review = Review(
            user_id=user_id,
            product_id=order_item.product_id,
            order_item_id=order_item.id,
            rating=data.rating,
            title=data.title,
            comment=data.comment,
            status=ReviewStatus.PENDING,
        )

        review = await self.review_repo.create(review)
        return self._to_read(review)

    async def update_review(
        self,
        review_id: UUID,
        user_id: UUID,
        data: ReviewUpdate,
    ) -> ReviewRead:
        review = await self.review_repo.get_by_id_for_update(review_id)

        if review is None:
            raise NotFoundError("Review", str(review_id))

        if review.user_id != user_id:
            raise ForbiddenError(
                "You cannot update another customer's review."
            )

        if review.status != ReviewStatus.PENDING:
            raise ConflictError(
                "Only pending reviews can be updated",
                str(review_id),
            )

        if "rating" in data.model_fields_set and data.rating is not None:
            review.rating = data.rating

        if "title" in data.model_fields_set:
            review.title = data.title

        if "comment" in data.model_fields_set:
            review.comment = data.comment

        review = await self.review_repo.save(review)
        return self._to_read(review)

    async def delete_review(
        self,
        review_id: UUID,
        user_id: UUID,
        is_admin: bool = False,
    ) -> None:
        review = await self.review_repo.get_by_id_for_update(review_id)

        if review is None:
            raise NotFoundError("Review", str(review_id))

        if not is_admin and review.user_id != user_id:
            raise ForbiddenError(
                "You cannot delete another customer's review."
            )

        await self.review_repo.delete(review)

    async def moderate_review(
        self,
        review_id: UUID,
        data: ReviewStatusUpdate,
    ) -> ReviewRead:
        review = await self.review_repo.get_by_id_for_update(review_id)

        if review is None:
            raise NotFoundError("Review", str(review_id))

        if review.status != ReviewStatus.PENDING:
            raise ConflictError(
                "Only pending reviews can be moderated",
                str(review_id),
            )

        review.status = data.status
        review = await self.review_repo.save(review)

        return self._to_read(review)

    async def get_review(self, review_id: UUID) -> ReviewRead:
        review = await self.review_repo.get_by_id(review_id)

        if review is None:
            raise NotFoundError("Review", str(review_id))

        return self._to_read(review)

    async def get_my_reviews(
        self,
        user_id: UUID,
        page: int = 1,
        page_size: int = 10,
    ) -> ReviewList:
        reviews, total = await self.review_repo.get_by_user(
            user_id,
            page,
            page_size,
        )

        return ReviewList(
            items=[self._to_read(review) for review in reviews],
            total=total,
            page=page,
            page_size=page_size,
        )

    async def get_product_reviews(
        self,
        product_id: UUID,
        page: int = 1,
        page_size: int = 10,
    ) -> ReviewList:
        reviews, total = await self.review_repo.get_by_product(
            product_id,
            page,
            page_size,
        )

        return ReviewList(
            items=[self._to_read(review) for review in reviews],
            total=total,
            page=page,
            page_size=page_size,
        )

    async def get_all_reviews(
        self,
        page: int = 1,
        page_size: int = 10,
        status: ReviewStatus | None = None,
    ) -> ReviewList:
        reviews, total = await self.review_repo.get_all(
            page,
            page_size,
            status,
        )

        return ReviewList(
            items=[self._to_read(review) for review in reviews],
            total=total,
            page=page,
            page_size=page_size,
        )
