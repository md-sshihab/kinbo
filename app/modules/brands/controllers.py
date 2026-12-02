from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.modules.brands.dependencies import BrandServiceDep
from app.modules.brands.schemas import (
    BrandCreate,
    BrandRead,
    BrandUpdate,
)
from app.modules.users.dependencies import require_admin


router = APIRouter(
    prefix="/brands",
    tags=["Brands"],
)


@router.post(
    "",
    response_model=BrandRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
async def create_brand(
    data: BrandCreate,
    service: BrandServiceDep,
) -> BrandRead:
    return await service.create(data)


@router.get(
    "",
    response_model=list[BrandRead],
)
async def get_brands(
    service: BrandServiceDep,
) -> list[BrandRead]:
    return await service.get_all()


@router.get(
    "/{brand_id}",
    response_model=BrandRead,
)
async def get_brand(
    brand_id: UUID,
    service: BrandServiceDep,
) -> BrandRead:
    return await service.get_by_id(brand_id)


@router.patch(
    "/{brand_id}",
    response_model=BrandRead,
    dependencies=[Depends(require_admin)],
)
async def update_brand(
    brand_id: UUID,
    data: BrandUpdate,
    service: BrandServiceDep,
) -> BrandRead:
    return await service.update(brand_id, data)


@router.delete(
    "/{brand_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin)],
)
async def delete_brand(
    brand_id: UUID,
    service: BrandServiceDep,
) -> None:
    await service.delete(brand_id)
