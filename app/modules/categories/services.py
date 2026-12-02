from uuid import UUID

from app.core.exceptions.errors import ConflictError, NotFoundError
from app.modules.categories.models import Category
from app.modules.categories.repositories import CategoryRepository
from app.modules.categories.schemas import (
    CategoryCreate,
    CategoryRead,
    CategoryUpdate,
)


class CategoryService:
    def __init__(self, repo: CategoryRepository) -> None:
        self.repo = repo

    async def create(self, data: CategoryCreate) -> CategoryRead:
        if await self.repo.exists_by_name(data.name):
            raise ConflictError("Category", data.name)

        if await self.repo.exists_by_slug(data.slug):
            raise ConflictError("Category", data.slug)

        category = Category(**data.model_dump())
        category = await self.repo.create(category)

        return CategoryRead.model_validate(category)

    async def get_all(self) -> list[CategoryRead]:
        categories = await self.repo.list_all()
        return [
            CategoryRead.model_validate(category)
            for category in categories
        ]

    async def get_by_id(self, category_id: UUID) -> CategoryRead:
        category = await self.repo.get_by_id(category_id)

        if category is None:
            raise NotFoundError("Category", str(category_id))

        return CategoryRead.model_validate(category)

    async def update(
        self,
        category_id: UUID,
        data: CategoryUpdate,
    ) -> CategoryRead:
        category = await self.repo.get_by_id(category_id)

        if category is None:
            raise NotFoundError("Category", str(category_id))

        update_data = data.model_dump(exclude_unset=True)

        if "name" in update_data and await self.repo.exists_by_name(
            update_data["name"]
        ):
            if update_data["name"].lower() != category.name.lower():
                raise ConflictError("Category", update_data["name"])

        if "slug" in update_data and await self.repo.exists_by_slug(
            update_data["slug"]
        ):
            if update_data["slug"] != category.slug:
                raise ConflictError("Category", update_data["slug"])

        for field, value in update_data.items():
            setattr(category, field, value)

        category = await self.repo.save(category)
        return CategoryRead.model_validate(category)

    async def delete(self, category_id: UUID) -> None:
        category = await self.repo.get_by_id(category_id)

        if category is None:
            raise NotFoundError("Category", str(category_id))

        if await self.repo.has_products(category_id):
            raise ConflictError(
                "Category",
                f"{category.name} is being used by products",
            )

        await self.repo.delete(category)
