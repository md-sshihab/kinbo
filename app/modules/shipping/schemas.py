import uuid
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ShippingZoneCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    is_active: bool = True

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Zone name cannot be empty")
        return value


class ShippingZoneUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    is_active: bool | None = None


class ShippingZoneRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    is_active: bool


class ShippingAreaCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Area name cannot be empty")
        return value


class ShippingAreaRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    zone_id: uuid.UUID
    name: str


class ShippingRateCreate(BaseModel):
    shipping_fee: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    free_shipping_threshold: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=12,
        decimal_places=2,
    )


class ShippingRateUpdate(BaseModel):
    shipping_fee: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=10,
        decimal_places=2,
    )
    free_shipping_threshold: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=12,
        decimal_places=2,
    )


class ShippingRateRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    zone_id: uuid.UUID
    shipping_fee: Decimal
    free_shipping_threshold: Decimal | None
