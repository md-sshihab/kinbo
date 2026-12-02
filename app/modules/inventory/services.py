
from uuid import UUID

from app.core.exceptions.errors import ConflictError, NotFoundError
from app.modules.audit_logs.repositories import AuditLogRepository
from app.modules.catalog.repositories import ProductRepository
from app.modules.inventory.models import (
    InventoryTransaction,
    InventoryTransactionType,
)
from app.modules.inventory.repositories import InventoryRepository
from app.modules.inventory.schemas import (
    InventoryTransactionList,
    InventoryTransactionRead,
    InventoryUpdate,
    LowStockProduct,
)


class InventoryService:
    def __init__(
        self,
        inventory_repo: InventoryRepository,
        product_repo: ProductRepository,
        audit_repo: AuditLogRepository,
    ) -> None:
        self.inventory_repo = inventory_repo
        self.product_repo = product_repo
        self.audit_repo = audit_repo

    async def update_stock(
        self,
        product_id: UUID,
        admin_id: UUID,
        data: InventoryUpdate,
    ) -> InventoryTransactionRead:
        product = await self.product_repo.get_by_id_for_update(
            product_id
        )

        if product is None:
            raise NotFoundError("Product", str(product_id))

        previous_stock = product.stock

        if data.transaction_type == InventoryTransactionType.STOCK_IN:
            new_stock = previous_stock + data.quantity

        elif data.transaction_type == InventoryTransactionType.STOCK_OUT:
            new_stock = previous_stock - data.quantity

            if new_stock < 0:
                raise ConflictError(
                    "Insufficient stock",
                    product.name,
                )

        else:
            new_stock = data.quantity

        product.stock = new_stock

        transaction = InventoryTransaction(
            product_id=product.id,
            admin_id=admin_id,
            transaction_type=data.transaction_type,
            quantity=data.quantity,
            previous_stock=previous_stock,
            new_stock=new_stock,
            reason=data.reason,
        )

        transaction = await self.inventory_repo.create(transaction)

        await self.audit_repo.create(
            {
                "admin_id": admin_id,
                "action": "STOCK_UPDATE",
                "resource_type": "INVENTORY",
                "resource_id": str(product.id),
                "description": (
                    f"Admin performed {data.transaction_type.value} "
                    f"for product {product.name}: "
                    f"stock changed from {previous_stock} to {new_stock}"
                ),
                "old_values": {
                    "stock": previous_stock,
                },
                "new_values": {
                    "stock": new_stock,
                    "transaction_type": data.transaction_type.value,
                    "quantity": data.quantity,
                    "reason": data.reason,
                    "transaction_id": str(transaction.id),
                },
            }
        )

        return InventoryTransactionRead.model_validate(transaction)

    async def get_product_history(
        self,
        product_id: UUID,
        page: int,
        page_size: int,
    ) -> InventoryTransactionList:
        product = await self.product_repo.get_by_id(product_id)

        if product is None:
            raise NotFoundError("Product", str(product_id))

        items, total = await self.inventory_repo.get_by_product(
            product_id,
            page,
            page_size,
        )

        return InventoryTransactionList(
            items=[
                InventoryTransactionRead.model_validate(item)
                for item in items
            ],
            total=total,
        )

    async def get_inventory_history(
        self,
        page: int,
        page_size: int,
    ) -> InventoryTransactionList:
        items, total = await self.inventory_repo.get_all(
            page,
            page_size,
        )

        return InventoryTransactionList(
            items=[
                InventoryTransactionRead.model_validate(item)
                for item in items
            ],
            total=total,
        )

    async def get_low_stock(
        self,
        threshold: int,
    ) -> list[LowStockProduct]:
        products = await self.inventory_repo.get_low_stock(threshold)

        return [
            LowStockProduct(
                product_id=product.id,
                product_name=product.name,
                current_stock=product.stock,
            )
            for product in products
        ]
