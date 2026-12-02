
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.reviews.models import ReviewStatus


class ReviewCreate(BaseModel):
    order_item_id: UUID
    rating: int = Field(ge=1, le=5)
    title: str | None = Field(default=None, max_length=255)
    comment: str | None = None


class ReviewUpdate(BaseModel):
    rating: int | None = Field(default=None, ge=1, le=5)
    title: str | None = Field(default=None, max_length=255)
    comment: str | None = None


class ReviewStatusUpdate(BaseModel):
    status: ReviewStatus


class ReviewRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    product_id: UUID
    order_item_id: UUID
    rating: int
    title: str | None
    comment: str | None
    status: ReviewStatus
    created_at: datetime
    updated_at: datetime


class ReviewList(BaseModel):
    items: list[ReviewRead]
    total: int
    page: int
    page_size: int
