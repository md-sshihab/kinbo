from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.inventory.models import InventoryTransactionType


class InventoryUpdate(BaseModel):
    transaction_type: InventoryTransactionType
    quantity: int = Field(gt=0)
    reason: str = Field(min_length=3, max_length=500)


class InventoryTransactionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    product_id: UUID
    admin_id: UUID
    transaction_type: InventoryTransactionType
    quantity: int
    previous_stock: int
    new_stock: int
    reason: str
    created_at: datetime


class InventoryTransactionList(BaseModel):
    items: list[InventoryTransactionRead]
    total: int


class LowStockProduct(BaseModel):
    product_id: UUID
    product_name: str
    current_stock: int
