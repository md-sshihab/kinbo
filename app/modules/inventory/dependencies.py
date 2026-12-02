
from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.audit_logs.repositories import AuditLogRepository
from app.modules.catalog.repositories import ProductRepository
from app.modules.inventory.repositories import InventoryRepository
from app.modules.inventory.services import InventoryService


def get_inventory_service(
    session: SessionDep,
) -> InventoryService:
    return InventoryService(
        inventory_repo=InventoryRepository(session),
        product_repo=ProductRepository(session),
        audit_repo=AuditLogRepository(session),
    )


InventoryServiceDep = Annotated[
    InventoryService,
    Depends(get_inventory_service),
]
