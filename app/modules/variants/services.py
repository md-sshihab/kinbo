
import uuid
from app.core.exceptions.errors import ConflictError, NotFoundError
from app.modules.catalog.repositories import ProductRepository
from app.modules.variants.models import ProductVariant
from app.modules.variants.repositories import ProductVariantRepository
from app.modules.variants.schemas import (
    ProductVariantCreate,
    ProductVariantRead,
    ProductVariantUpdate,
)


class ProductVariantService:
    def __init__(
        self,
        repo: ProductVariantRepository,
        product_repo: ProductRepository,
    ):
        self.repo = repo
        self.product_repo = product_repo

    async def create(
        self,
        product_id: uuid.UUID,
        data: ProductVariantCreate,
    ) -> ProductVariantRead:
        product = await self.product_repo.get_by_id(product_id)
        if product is None:
            raise NotFoundError("Product", str(product_id))

        variant = ProductVariant(
            product_id=product_id,
            **data.model_dump(),
        )

        try:
            variant = await self.repo.create(variant)
        except Exception as exc:
            if "uq_product_variant_sku" in str(exc):
                raise ConflictError(
                    "ProductVariant",
                    f"SKU '{data.sku}' already exists for this product",
                ) from exc
            raise

        return ProductVariantRead.model_validate(variant)

    async def get_by_product(
        self,
        product_id: uuid.UUID,
    ) -> list[ProductVariantRead]:
        product = await self.product_repo.get_by_id(product_id)
        if product is None:
            raise NotFoundError("Product", str(product_id))

        variants = await self.repo.get_by_product(product_id)
        return [
            ProductVariantRead.model_validate(variant)
            for variant in variants
        ]

    async def get_by_id(
        self,
        variant_id: uuid.UUID,
    ) -> ProductVariantRead:
        variant = await self.repo.get_by_id(variant_id)
        if variant is None:
            raise NotFoundError("ProductVariant", str(variant_id))

        return ProductVariantRead.model_validate(variant)

    async def update(
        self,
        variant_id: uuid.UUID,
        data: ProductVariantUpdate,
    ) -> ProductVariantRead:
        variant = await self.repo.get_by_id(variant_id)
        if variant is None:
            raise NotFoundError("ProductVariant", str(variant_id))

        for field, value in data.model_dump(exclude_unset=True).items():
            if value is None:
                raise ValueError(f"{field} cannot be null")
            setattr(variant, field, value)

        try:
            variant = await self.repo.save(variant)
        except Exception as exc:
            if "uq_product_variant_sku" in str(exc):
                raise ConflictError(
                    "ProductVariant",
                    f"SKU '{variant.sku}' already exists for this product",
                ) from exc
            raise

        return ProductVariantRead.model_validate(variant)

    async def delete(self, variant_id: uuid.UUID) -> None:
        variant = await self.repo.get_by_id(variant_id)
        if variant is None:
            raise NotFoundError("ProductVariant", str(variant_id))

        await self.repo.delete(variant)
