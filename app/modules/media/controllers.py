import uuid

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    Response,
    UploadFile,
    status,
)

from app.modules.media.dependencies import ProductImageServiceDep
from app.modules.media.schemas import (
    ProductImageRead,
    ProductImageUpdate,
)
from app.modules.users.dependencies import require_admin

router = APIRouter(
    prefix="/products/{product_id}/images",
    tags=["Product Images"],
)


@router.post(
    "",
    response_model=ProductImageRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
async def upload_product_image(
    product_id: uuid.UUID,
    service: ProductImageServiceDep,
    file: UploadFile = File(...),  # noqa: B008
    alt_text: str | None = Form(default=None),
    sort_order: int = Form(default=0),
    is_primary: bool = Form(default=False),
):
    return await service.upload(
        product_id=product_id,
        file=file,
        alt_text=alt_text,
        sort_order=sort_order,
        is_primary=is_primary,
    )


@router.get(
    "",
    response_model=list[ProductImageRead],
)
async def get_product_images(
    product_id: uuid.UUID,
    service: ProductImageServiceDep,
):
    return await service.get_by_product(product_id)


@router.patch(
    "/{image_id}",
    response_model=ProductImageRead,
    dependencies=[Depends(require_admin)],
)
async def update_product_image(
    product_id: uuid.UUID,
    image_id: uuid.UUID,
    data: ProductImageUpdate,
    service: ProductImageServiceDep,
):
    images = await service.get_by_product(product_id)

    if not any(image.id == image_id for image in images):
        from app.core.exceptions.errors import NotFoundError

        raise NotFoundError("ProductImage", str(image_id))

    return await service.update(image_id, data)


@router.patch(
    "/{image_id}/primary",
    response_model=ProductImageRead,
    dependencies=[Depends(require_admin)],
)
async def set_primary_image(
    product_id: uuid.UUID,
    image_id: uuid.UUID,
    service: ProductImageServiceDep,
):
    images = await service.get_by_product(product_id)

    if not any(image.id == image_id for image in images):
        from app.core.exceptions.errors import NotFoundError

        raise NotFoundError("ProductImage", str(image_id))

    return await service.set_primary(image_id)


@router.delete(
    "/{image_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin)],
)
async def delete_product_image(
    product_id: uuid.UUID,
    image_id: uuid.UUID,
    service: ProductImageServiceDep,
):
    images = await service.get_by_product(product_id)

    if not any(image.id == image_id for image in images):
        from app.core.exceptions.errors import NotFoundError

        raise NotFoundError("ProductImage", str(image_id))

    await service.delete(image_id)

    return Response(status_code=status.HTTP_204_NO_CONTENT)
