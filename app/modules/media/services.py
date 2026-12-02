
import uuid

from app.core.exceptions.errors import NotFoundError
from app.modules.catalog.repositories import ProductRepository
from app.modules.media.models import ProductImage
from app.modules.media.repositories import ProductImageRepository
from app.modules.media.schemas import (
    ProductImageRead,
    ProductImageUpdate,
)
from fastapi import UploadFile

from app.modules.media.storage import LocalImageStorage



class ProductImageService:
    def __init__(
        self,
        repo: ProductImageRepository,
        product_repo: ProductRepository,
        storage: LocalImageStorage,
    ) -> None:
        self.repo = repo
        self.product_repo = product_repo
        self.storage = storage


    async def upload(
        self,
        product_id: uuid.UUID,
        file: UploadFile,
        alt_text: str | None = None,
        sort_order: int = 0,
        is_primary: bool = False,
    ) -> ProductImageRead:
        product = await self.product_repo.get_by_id(product_id)
        if product is None:
            raise NotFoundError("Product", str(product_id))

        images = await self.repo.get_by_product(product_id)

        image_url, storage_key = await self.storage.save_product_image(file)

        make_primary = is_primary or not images

        try:
            if make_primary:
                for image in images:
                    if image.is_primary:
                        image.is_primary = False
                        await self.repo.save(image)

            image = ProductImage(
                product_id=product_id,
                image_url=image_url,
                storage_key=storage_key,
                alt_text=alt_text,
                sort_order=sort_order,
                is_primary=make_primary,
            )

            image = await self.repo.create(image)

        except Exception:
            self.storage.delete_product_image(storage_key)
            raise

        return ProductImageRead.model_validate(image)


    async def get_by_product(
        self,
        product_id: uuid.UUID,
    ) -> list[ProductImageRead]:
        product = await self.product_repo.get_by_id(product_id)
        if product is None:
            raise NotFoundError("Product", str(product_id))

        images = await self.repo.get_by_product(product_id)
        return [
            ProductImageRead.model_validate(image)
            for image in images
        ]

    async def update(
        self,
        image_id: uuid.UUID,
        data: ProductImageUpdate,
    ) -> ProductImageRead:
        image = await self.repo.get_by_id(image_id)
        if image is None:
            raise NotFoundError("ProductImage", str(image_id))

        updates = data.model_dump(exclude_unset=True)

        for field, value in updates.items():
            setattr(image, field, value)

        if image.is_primary:
            images = await self.repo.get_by_product(image.product_id)
            for other in images:
                if other.id != image.id:
                    other.is_primary = False
                    await self.repo.save(other)

        image = await self.repo.save(image)
        return ProductImageRead.model_validate(image)

    async def set_primary(
        self,
        image_id: uuid.UUID,
    ) -> ProductImageRead:
        image = await self.repo.get_by_id(image_id)
        if image is None:
            raise NotFoundError("ProductImage", str(image_id))

        images = await self.repo.get_by_product(image.product_id)

        for other in images:
            other.is_primary = other.id == image.id
            await self.repo.save(other)

        return ProductImageRead.model_validate(image)

    async def delete(self, image_id):
        image = await self.repo.get_by_id(image_id)
        if image is None:
            raise NotFoundError("ProductImage", str(image_id))

        await self.repo.delete(image)
        self.storage.delete_product_image(image.storage_key)
