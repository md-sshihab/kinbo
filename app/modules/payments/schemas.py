
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.payments.models import PaymentMethod, PaymentStatus


class PaymentCreate(BaseModel):
    method: PaymentMethod


class PaymentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    order_id: UUID
    method: PaymentMethod
    status: PaymentStatus
    amount: Decimal
    transaction_id: str | None
    provider: str | None
    created_at: datetime


class PaymentStatusUpdate(BaseModel):
    status: PaymentStatus
    transaction_id: str | None = Field(
        default=None,
        max_length=255,
    )
    provider: str | None = Field(
        default=None,
        max_length=100,
    )


class PaymentInitiateResponse(BaseModel):
    payment_id: UUID
    gateway_url: str
    status: PaymentStatus
