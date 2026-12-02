from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.modules.catalog.schemas import ProductRead


class RecentlyViewedRead(BaseModel):
    id: UUID
    product_id: UUID
    viewed_at: datetime
    view_count: int
    product: ProductRead

    model_config = ConfigDict(from_attributes=True)


class RecentlyViewedList(BaseModel):
    items: list[RecentlyViewedRead]
    total: int
