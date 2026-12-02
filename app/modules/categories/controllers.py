from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.modules.categories.dependencies import CategoryServiceDep
from app.modules.categories.schemas import (
    CategoryCreate,
    CategoryRead,
    CategoryUpdate,
)
from app.modules.users.dependencies import require_admin


router = APIRouter(
    prefix="/categories",
    tags=["Categories"],
)


@router.post(
    "",
    response_model=CategoryRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
async def create_category(
    data: CategoryCreate,
    service: CategoryServiceDep,
) -> CategoryRead:
    return await service.create(data)


@router.get(
    "",
    response_model=list[CategoryRead],
)
async def get_categories(
    service: CategoryServiceDep,
) -> list[CategoryRead]:
    return await service.get_all()


@router.get(
    "/{category_id}",
    response_model=CategoryRead,
)
async def get_category(
    category_id: UUID,
    service: CategoryServiceDep,
) -> CategoryRead:
    return await service.get_by_id(category_id)


@router.patch(
    "/{category_id}",
    response_model=CategoryRead,
    dependencies=[Depends(require_admin)],
)
async def update_category(
    category_id: UUID,
    data: CategoryUpdate,
    service: CategoryServiceDep,
) -> CategoryRead:
    return await service.update(category_id, data)


@router.delete(
    "/{category_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin)],
)
async def delete_category(
    category_id: UUID,
    service: CategoryServiceDep,
) -> None:
    await service.delete(category_id)
