from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.modules.users.dependencies import require_admin
from app.modules.bundles.dependencies import ProductBundleServiceDep
from app.modules.bundles.schemas import (
    ProductBundleCreate,
    ProductBundleList,
    ProductBundleRead,
    ProductBundleUpdate,
)


router = APIRouter(
    prefix="/bundles",
    tags=["Product Bundles"],
)


@router.post(
    "",
    response_model=ProductBundleRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
async def create_bundle(
    data: ProductBundleCreate,
    service: ProductBundleServiceDep,
):
    bundle = await service.create_bundle(data)
    return await service.get_bundle(bundle.id, active_only=False)


@router.get(
    "",
    response_model=ProductBundleList,
    status_code=status.HTTP_200_OK,
)
async def get_bundles(
    service: ProductBundleServiceDep,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    return await service.get_bundles(
        page=page,
        page_size=page_size,
        active_only=True,
    )

@router.get(
    "/{bundle_id}",
    response_model=ProductBundleRead,
    status_code=status.HTTP_200_OK,
)
async def get_bundle(
    bundle_id: UUID,
    service: ProductBundleServiceDep,
):
    return await service.get_bundle(bundle_id)


@router.patch(
    "/{bundle_id}",
    response_model=ProductBundleRead,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
async def update_bundle(
    bundle_id: UUID,
    data: ProductBundleUpdate,
    service: ProductBundleServiceDep,
):
    await service.update_bundle(bundle_id, data)
    return await service.get_bundle(
        bundle_id,
        active_only=False,
    )


@router.delete(
    "/{bundle_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin)],
)
async def delete_bundle(
    bundle_id: UUID,
    service: ProductBundleServiceDep,
) -> None:
    await service.delete_bundle(bundle_id)
