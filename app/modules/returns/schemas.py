from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.returns.models import ReturnStatus


class ReturnItemCreate(BaseModel):
    order_item_id: UUID
    quantity: int = Field(gt=0)


class ReturnCreate(BaseModel):
    order_id: UUID
    reason: str = Field(min_length=10, max_length=1000)
    items: list[ReturnItemCreate] = Field(min_length=1)


class ReturnReview(BaseModel):
    status: ReturnStatus
    admin_note: str | None = Field(default=None, max_length=1000)


class ReturnItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    order_item_id: UUID
    quantity: int


class ReturnRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    order_id: UUID
    user_id: UUID
    status: ReturnStatus
    reason: str
    admin_note: str | None
    items: list[ReturnItemRead]
    created_at: datetime
    updated_at: datetime


class ReturnList(BaseModel):
    items: list[ReturnRead]
    total: int
