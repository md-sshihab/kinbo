from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, computed_field

from app.modules.orders.models import OrderStatus


class OrderCreate(BaseModel):
    address_id: UUID
    coupon_code: str | None = Field(default=None, min_length=3, max_length=50)


class OrderStatusUpdate(BaseModel):
    status: OrderStatus


class OrderItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    product_id: UUID
    variant_id: UUID | None
    variant_name: str | None
    variant_sku: str | None
    bundle_id: UUID | None
    bundle_name: str | None
    product_name: str
    quantity: int
    unit_price: Decimal

    @computed_field
    @property
    def subtotal(self) -> Decimal:
        return self.quantity * self.unit_price


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    status: OrderStatus
    total_amount: Decimal
    coupon_id: UUID | None
    coupon_code: str | None
    discount_amount: Decimal
    bundle_discount_amount: Decimal
    shipping_amount: Decimal
    shipping_zone_name: str | None
    shipping_address: str
    items: list[OrderItemRead]
    created_at: datetime


class OrderList(BaseModel):
    items: list[OrderRead]
    total: int
    page: int
    page_size: int
