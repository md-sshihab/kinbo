import uuid
from decimal import Decimal
from enum import Enum
from typing import Any
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)
from app.modules.media.schemas import ProductImageRead


class ProductBase(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    brand_id: uuid.UUID
    category_id: uuid.UUID
    price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    stock: int = Field(ge=0)
    warranty_months: int = Field(ge=0, default=12)
    description: str = ""
    specs: dict[str, Any] = Field(default_factory=dict)


class ProductCreate(ProductBase):
    slug: str = Field(min_length=2, max_length=255)


class ProductRead(ProductBase):
    id: uuid.UUID
    slug: str
    brand: str
    category: str
    in_stock: bool
    average_rating: float = 0.0
    review_count: int = 0
    images: list[ProductImageRead] = Field(default_factory=list)
    primary_image: ProductImageRead | None = None
    model_config = ConfigDict(from_attributes=True)


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    brand_id: uuid.UUID | None = None
    category_id: uuid.UUID | None = None
    price: Decimal | None = Field(
        default=None, gt=0, max_digits=10, decimal_places=2
    )
    stock: int | None = Field(default=None, ge=0)
    warranty_months: int | None = Field(default=None, ge=0)
    description: str | None = None
    specs: dict[str, Any] | None = None

    @field_validator(
        "name",
        "brand_id",
        "category_id",
        "price",
        "stock",
        "warranty_months",
        "description",
        "specs",
        mode="before",
    )
    @classmethod
    def reject_null(cls, value: Any) -> Any:
        if value is None:
            raise ValueError("Field cannot be null")
        return value


class SortOption(str, Enum):
    NEWEST = "newest"
    PRICE_ASC = "price_asc"
    PRICE_DESC = "price_desc"
    NAME = "name"


class ProductFilters(BaseModel):
    q: str | None = Field(default=None, min_length=2, max_length=100)
    category_id: uuid.UUID | None = None
    brand_id: uuid.UUID | None = None
    min_price: Decimal | None = Field(default=None, ge=0)
    max_price: Decimal | None = Field(default=None, gt=0)
    in_stock: bool | None = None
    sort: SortOption = SortOption.NEWEST
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1, le=100)

    @model_validator(mode="after")
    def validate_price_range(self):
        if (
            self.min_price is not None
            and self.max_price is not None
            and self.min_price > self.max_price
        ):
            raise ValueError("min_price cannot be greater than max_price")
        return self


class Page(BaseModel):
    items: list[ProductRead]
    total: int
    page: int
    page_size: int
