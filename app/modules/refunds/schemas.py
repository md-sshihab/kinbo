
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.refunds.models import RefundStatus


class RefundCreate(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    reason: str | None = Field(default=None, max_length=1000)



class RefundRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    payment_id: UUID
    amount: Decimal
    status: RefundStatus
    provider_refund_id: str | None
    reason: str | None
    created_at: datetime
    updated_at: datetime


class RefundList(BaseModel):
    items: list[RefundRead]
    total: int
