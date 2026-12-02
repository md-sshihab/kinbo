from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class WishlistCreate(BaseModel):
    product_id: UUID


class WishlistRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    product_id: UUID
    created_at: datetime


class WishlistList(BaseModel):
    items: list[WishlistRead]
    total: int
