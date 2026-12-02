
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.modules.inventory.dependencies import InventoryServiceDep
from app.modules.inventory.schemas import (
    InventoryTransactionList,
    InventoryTransactionRead,
    InventoryUpdate,
    LowStockProduct,
)
from app.modules.users.dependencies import AdminDep, require_admin


router = APIRouter(
    prefix="/inventory",
    tags=["Inventory"],
)


@router.post(
    "/products/{product_id}/stock",
    response_model=InventoryTransactionRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
async def update_stock(
    product_id: UUID,
    data: InventoryUpdate,
    admin: AdminDep,
    service: InventoryServiceDep,
) -> InventoryTransactionRead:
    return await service.update_stock(
        product_id=product_id,
        admin_id=admin.id,
        data=data,
    )


@router.get(
    "/products/{product_id}/history",
    response_model=InventoryTransactionList,
    dependencies=[Depends(require_admin)],
)
async def get_product_history(
    product_id: UUID,
    service: InventoryServiceDep,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> InventoryTransactionList:
    return await service.get_product_history(
        product_id,
        page,
        page_size,
    )


@router.get(
    "/history",
    response_model=InventoryTransactionList,
    dependencies=[Depends(require_admin)],
)
async def get_inventory_history(
    service: InventoryServiceDep,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> InventoryTransactionList:
    return await service.get_inventory_history(page, page_size)


@router.get(
    "/low-stock",
    response_model=list[LowStockProduct],
    dependencies=[Depends(require_admin)],
)
async def get_low_stock(
    service: InventoryServiceDep,
    threshold: int = Query(default=5, ge=0),
) -> list[LowStockProduct]:
    return await service.get_low_stock(threshold)
