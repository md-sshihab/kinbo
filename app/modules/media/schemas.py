
import uuid

from pydantic import BaseModel, ConfigDict, Field


class ProductImageUpdate(BaseModel):
    alt_text: str | None = Field(default=None, max_length=255)
    sort_order: int | None = Field(default=None, ge=0)
    is_primary: bool | None = None


class ProductImageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    product_id: uuid.UUID
    image_url: str
    alt_text: str | None
    sort_order: int
    is_primary: bool
