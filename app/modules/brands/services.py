from uuid import UUID

from app.core.exceptions.errors import ConflictError, NotFoundError
from app.modules.brands.models import Brand
from app.modules.brands.repositories import BrandRepository
from app.modules.brands.schemas import (
    BrandCreate,
    BrandRead,
    BrandUpdate,
)


class BrandService:
    def __init__(self, repo: BrandRepository) -> None:
        self.repo = repo

    async def create(self, data: BrandCreate) -> BrandRead:
        if await self.repo.exists_by_name(data.name):
            raise ConflictError("Brand", data.name)

        if await self.repo.exists_by_slug(data.slug):
            raise ConflictError("Brand", data.slug)

        brand = Brand(**data.model_dump())
        brand = await self.repo.create(brand)

        return BrandRead.model_validate(brand)

    async def get_all(self) -> list[BrandRead]:
        brands = await self.repo.list_all()
        return [
            BrandRead.model_validate(brand)
            for brand in brands
        ]

    async def get_by_id(self, brand_id: UUID) -> BrandRead:
        brand = await self.repo.get_by_id(brand_id)

        if brand is None:
            raise NotFoundError("Brand", str(brand_id))

        return BrandRead.model_validate(brand)

    async def update(
        self,
        brand_id: UUID,
        data: BrandUpdate,
    ) -> BrandRead:
        brand = await self.repo.get_by_id(brand_id)

        if brand is None:
            raise NotFoundError("Brand", str(brand_id))

        update_data = data.model_dump(exclude_unset=True)

        if "name" in update_data and await self.repo.exists_by_name(
            update_data["name"]
        ):
            if update_data["name"].lower() != brand.name.lower():
                raise ConflictError("Brand", update_data["name"])

        if "slug" in update_data and await self.repo.exists_by_slug(
            update_data["slug"]
        ):
            if update_data["slug"] != brand.slug:
                raise ConflictError("Brand", update_data["slug"])

        for field, value in update_data.items():
            setattr(brand, field, value)

        brand = await self.repo.save(brand)
        return BrandRead.model_validate(brand)

    async def delete(self, brand_id: UUID) -> None:
        brand = await self.repo.get_by_id(brand_id)

        if brand is None:
            raise NotFoundError("Brand", str(brand_id))

        if await self.repo.has_products(brand_id):
            raise ConflictError(
                "Brand",
                f"{brand.name} is being used by products",
            )

        await self.repo.delete(brand)
