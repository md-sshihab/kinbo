import uuid

from fastapi import APIRouter, Depends, Response, status

from app.modules.users.dependencies import require_admin
from app.modules.variants.dependencies import ProductVariantServiceDep
from app.modules.variants.schemas import (
    ProductVariantCreate,
    ProductVariantRead,
    ProductVariantUpdate,
)

router = APIRouter(
    prefix="/products/{product_id}/variants",
    tags=["Product Variants"],
)


@router.post(
    "",
    response_model=ProductVariantRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
async def create_variant(
    product_id: uuid.UUID,
    data: ProductVariantCreate,
    service: ProductVariantServiceDep,
):
    return await service.create(product_id, data)


@router.get(
    "",
    response_model=list[ProductVariantRead],
)
async def get_product_variants(
    product_id: uuid.UUID,
    service: ProductVariantServiceDep,
):
    return await service.get_by_product(product_id)


@router.get(
    "/{variant_id}",
    response_model=ProductVariantRead,
)
async def get_variant(
    product_id: uuid.UUID,
    variant_id: uuid.UUID,
    service: ProductVariantServiceDep,
):
    variant = await service.get_by_id(variant_id)

    if variant.product_id != product_id:
        from app.core.exceptions import NotFoundError

        raise NotFoundError("ProductVariant", str(variant_id))

    return variant


@router.patch(
    "/{variant_id}",
    response_model=ProductVariantRead,
    dependencies=[Depends(require_admin)],
)
async def update_variant(
    product_id: uuid.UUID,
    variant_id: uuid.UUID,
    data: ProductVariantUpdate,
    service: ProductVariantServiceDep,
):
    variant = await service.get_by_id(variant_id)

    if variant.product_id != product_id:
        from app.core.exceptions import NotFoundError

        raise NotFoundError("ProductVariant", str(variant_id))

    return await service.update(variant_id, data)


@router.delete(
    "/{variant_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin)],
)
async def delete_variant(
    product_id: uuid.UUID,
    variant_id: uuid.UUID,
    service: ProductVariantServiceDep,
):
    variant = await service.get_by_id(variant_id)

    if variant.product_id != product_id:
        from app.core.exceptions import NotFoundError

        raise NotFoundError("ProductVariant", str(variant_id))

    await service.delete(variant_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
