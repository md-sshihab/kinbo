
from decimal import Decimal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)



class CartItemAdd(BaseModel):
    product_id: UUID | None = None
    variant_id: UUID | None = None
    bundle_id: UUID | None = None
    quantity: int = Field(default=1, gt=0, le=99)

    @model_validator(mode="after")
    def validate_item(self):
        if (self.product_id is None) == (self.bundle_id is None):
            raise ValueError(
                "Provide either product_id or bundle_id"
            )

        if self.bundle_id is not None and self.variant_id is not None:
            raise ValueError(
                "Bundle cannot have a variant_id"
            )

        return self


class CartItemUpdate(BaseModel):
    quantity: int = Field(gt=0, le=99)



class CartItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    product_id: UUID | None
    variant_id: UUID | None
    variant_name: str | None
    variant_sku: str | None
    variant_attributes: dict | None
    product_name: str | None
    product_slug: str | None
    bundle_id: UUID | None
    bundle_name: str | None
    bundle_discount_type: str | None
    bundle_discount_value: Decimal | None
    unit_price: Decimal
    quantity: int
    subtotal: Decimal


class CartRead(BaseModel):
    id: UUID
    items: list[CartItemRead]
    total_items: int
    total_price: Decimal
