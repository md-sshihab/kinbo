from decimal import Decimal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)

from app.modules.bundles.models import BundleDiscountType
from app.modules.catalog.schemas import ProductRead


class BundleItemCreate(BaseModel):
    product_id: UUID
    quantity: int = Field(default=1, gt=0)


class ProductBundleCreate(BaseModel):
    name: str = Field(min_length=3, max_length=150)
    description: str | None = None
    discount_type: BundleDiscountType
    discount_value: Decimal = Field(ge=0)
    items: list[BundleItemCreate] = Field(min_length=2)

    @model_validator(mode="after")
    def validate_discount(self):
        if (
            self.discount_type == BundleDiscountType.PERCENTAGE
            and self.discount_value > 100
        ):
            raise ValueError("Percentage discount cannot exceed 100.")

        product_ids = [item.product_id for item in self.items]

        if len(product_ids) != len(set(product_ids)):
            raise ValueError("Duplicate products are not allowed.")

        return self


class ProductBundleUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=150)
    description: str | None = None
    discount_value: Decimal | None = Field(default=None, ge=0)
    is_active: bool | None = None


class BundleItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    product_id: UUID
    quantity: int
    product: ProductRead


class ProductBundleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str | None
    discount_type: BundleDiscountType
    discount_value: Decimal
    is_active: bool
    items: list[BundleItemRead]
    subtotal: Decimal
    discount_amount: Decimal
    final_price: Decimal


class ProductBundleList(BaseModel):
    items: list[ProductBundleRead]
    total: int
