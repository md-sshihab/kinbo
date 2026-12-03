from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.deliveries.models import DeliveryStatus


class DeliveryCreate(BaseModel):
    order_id: UUID


class DeliveryAssign(BaseModel):
    courier_name: str = Field(min_length=2, max_length=100)
    tracking_number: str = Field(min_length=3, max_length=150)
    estimated_delivery: datetime | None = None


class DeliveryStatusUpdate(BaseModel):
    status: DeliveryStatus
    failed_reason: str | None = Field(default=None, max_length=1000)


class DeliveryTrackingEventCreate(BaseModel):
    description: str | None = Field(
        default=None,
        max_length=500,
    )
    location: str | None = Field(
        default=None,
        max_length=255,
    )


class DeliveryTrackingEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    delivery_id: UUID
    status: DeliveryStatus
    description: str | None
    location: str | None
    created_at: datetime


class DeliveryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    order_id: UUID
    courier_name: str | None
    tracking_number: str | None
    status: DeliveryStatus
    estimated_delivery: datetime | None
    shipped_at: datetime | None
    delivered_at: datetime | None
    failed_reason: str | None
    created_at: datetime
    updated_at: datetime


class DeliveryList(BaseModel):
    items: list[DeliveryRead]
    total: int
