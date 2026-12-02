
from app.core.exceptions.errors import ConflictError, NotFoundError
from app.core.config import get_settings
from app.modules.audit_logs.repositories import AuditLogRepository
from app.modules.brands.repositories import BrandRepository
from app.modules.categories.repositories import CategoryRepository
from app.modules.catalog.models import Product
from app.modules.catalog.repositories import ProductRepository
from app.modules.catalog.schemas import (
    Page,
    ProductCreate,
    ProductFilters,
    ProductRead,
    ProductUpdate,
)


class ProductService:
    """Business rules for product operations."""

    def __init__(
        self,
        repo: ProductRepository,
        brand_repo: BrandRepository,
        category_repo: CategoryRepository,
        audit_repo: AuditLogRepository,
    ) -> None:
        self.repo = repo
        self.brand_repo = brand_repo
        self.category_repo = category_repo
        self.audit_repo = audit_repo

    async def create_product(
        self,
        data: ProductCreate,
        admin_id,
    ) -> ProductRead:
        if await self.repo.exists_by_slug(data.slug):
            raise ConflictError("Product", data.slug)

        brand = await self.brand_repo.get_by_id(data.brand_id)
        if brand is None:
            raise NotFoundError("Brand", str(data.brand_id))

        category = await self.category_repo.get_by_id(data.category_id)
        if category is None:
            raise NotFoundError("Category", str(data.category_id))

        product = Product(**data.model_dump())
        product.brand = brand
        product.category = category

        product = await self.repo.add(product)

        await self.audit_repo.create({
            "admin_id": admin_id,
            "action": "CREATE",
            "resource_type": "PRODUCT",
            "resource_id": str(product.id),
            "description": f"Created product: {product.name}",
            "new_values": {
                "name": product.name,
                "slug": product.slug,
                "price": str(product.price),
                "stock": product.stock,
                "brand_id": str(product.brand_id),
                "category_id": str(product.category_id),
            },
        })

        return await self._to_read(product)

    async def get_product(self, slug: str) -> ProductRead:
        product = await self.repo.get_by_slug(slug)

        if product is None:
            raise NotFoundError("Product", slug)

        return await self._to_read(product)

    async def get_all_products(self, filters: ProductFilters) -> Page:
        items, total = await self.repo.search(filters)

        return Page(
            items=await self._to_reads(items),
            total=total,
            page=filters.page,
            page_size=filters.page_size,
        )

    async def update_product(
        self,
        slug: str,
        data: ProductUpdate,
        admin_id,
    ) -> ProductRead:
        product = await self.repo.get_by_slug(slug)

        if product is None:
            raise NotFoundError("Product", slug)

        update_data = data.model_dump(exclude_unset=True)

        old_values = {
            field: str(getattr(product, field))
            for field in update_data
            if field not in ("brand_id", "category_id")
        }

        if "brand_id" in update_data:
            brand = await self.brand_repo.get_by_id(
                update_data["brand_id"]
            )
            if brand is None:
                raise NotFoundError(
                    "Brand", str(update_data["brand_id"])
                )
            product.brand = brand
            old_values["brand_id"] = str(product.brand_id)

        if "category_id" in update_data:
            category = await self.category_repo.get_by_id(
                update_data["category_id"]
            )
            if category is None:
                raise NotFoundError(
                    "Category", str(update_data["category_id"])
                )
            product.category = category
            old_values["category_id"] = str(product.category_id)

        for field, value in update_data.items():
            if field not in ("brand_id", "category_id"):
                setattr(product, field, value)

        product = await self.repo.save(product)

        await self.audit_repo.create({
            "admin_id": admin_id,
            "action": "UPDATE",
            "resource_type": "PRODUCT",
            "resource_id": str(product.id),
            "description": f"Updated product: {product.name}",
            "old_values": old_values,
            "new_values": {
                field: str(value)
                for field, value in update_data.items()
            },
        })

        return await self._to_read(product)

    async def archive_product(
        self,
        slug: str,
        admin_id,
    ) -> None:
        product = await self.repo.get_by_slug(slug)

        if product is None:
            raise NotFoundError("Product", slug)

        old_values = {"is_active": product.is_active}

        product.is_active = False
        await self.repo.save(product)

        await self.audit_repo.create({
            "admin_id": admin_id,
            "action": "ARCHIVE",
            "resource_type": "PRODUCT",
            "resource_id": str(product.id),
            "description": f"Archived product: {product.name}",
            "old_values": old_values,
            "new_values": {"is_active": False},
        })

    def _product_read_data(self, product: Product) -> dict:
        settings = get_settings()
        base_url = settings.BACKEND_PUBLIC_URL.rstrip("/")

        images = [
            {
                "id": image.id,
                "product_id": image.product_id,
                "image_url": f"{base_url}{image.image_url}",
                "alt_text": image.alt_text,
                "sort_order": image.sort_order,
                "is_primary": image.is_primary,
            }
            for image in product.images
        ]

        primary_image = next(
            (image for image in images if image["is_primary"]),
            None,
        )

        return {
            "id": product.id,
            "name": product.name,
            "slug": product.slug,
            "brand_id": product.brand_id,
            "category_id": product.category_id,
            "brand": product.brand.name,
            "category": product.category.name,
            "price": product.price,
            "stock": product.stock,
            "warranty_months": product.warranty_months,
            "description": product.description,
            "specs": product.specs,
            "in_stock": product.in_stock,
            "images": images,
            "primary_image": primary_image,
        }

    async def _to_read(self, product: Product) -> ProductRead:
        stats = await self.repo.get_rating_stats([product.id])
        average_rating, review_count = stats.get(
            product.id, (0.0, 0)
        )

        return ProductRead.model_validate(
            self._product_read_data(product)
        ).model_copy(
            update={
                "average_rating": round(average_rating, 2),
                "review_count": review_count,
            }
        )

    async def _to_reads(
        self,
        products: list[Product],
    ) -> list[ProductRead]:
        stats = await self.repo.get_rating_stats(
            [product.id for product in products]
        )

        return [
            ProductRead.model_validate(
                self._product_read_data(product)
            ).model_copy(
                update={
                    "average_rating": round(
                        stats.get(product.id, (0.0, 0))[0], 2
                    ),
                    "review_count": stats.get(
                        product.id, (0.0, 0)
                    )[1],
                }
            )
            for product in products
        ]
