from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)

from app.modules.coupons.models import DiscountType


class CouponCreate(BaseModel):
    code: str = Field(min_length=3, max_length=50)
    description: str | None = Field(default=None, max_length=500)
    discount_type: DiscountType
    discount_value: Decimal = Field(gt=0)
    min_order_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    max_discount_amount: Decimal | None = Field(default=None, gt=0)
    usage_limit: int | None = Field(default=None, gt=0)
    starts_at: datetime
    expires_at: datetime

    @model_validator(mode="after")
    def validate_coupon(self):
        if self.expires_at <= self.starts_at:
            raise ValueError("Expiry must be after start date.")

        if (
            self.discount_type == DiscountType.PERCENTAGE
            and self.discount_value > 100
        ):
            raise ValueError("Percentage discount cannot exceed 100.")

        return self


class CouponUpdate(BaseModel):
    description: str | None = Field(default=None, max_length=500)
    discount_value: Decimal | None = Field(default=None, gt=0)
    min_order_amount: Decimal | None = Field(default=None, ge=0)
    max_discount_amount: Decimal | None = Field(default=None, gt=0)
    usage_limit: int | None = Field(default=None, gt=0)
    starts_at: datetime | None = None
    expires_at: datetime | None = None
    is_active: bool | None = None


class CouponRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    description: str | None
    discount_type: DiscountType
    discount_value: Decimal
    min_order_amount: Decimal
    max_discount_amount: Decimal | None
    usage_limit: int | None
    usage_count: int
    starts_at: datetime
    expires_at: datetime
    is_active: bool
    created_at: datetime


class CouponList(BaseModel):
    items: list[CouponRead]
    total: int


class CouponApply(BaseModel):
    code: str = Field(min_length=3, max_length=50)
    order_amount: Decimal = Field(gt=0)


class CouponApplyRead(BaseModel):
    coupon_code: str
    discount_amount: Decimal
    final_amount: Decimal
