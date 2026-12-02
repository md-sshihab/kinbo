from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.categories.repositories import CategoryRepository
from app.modules.categories.services import CategoryService


def get_category_service(session: SessionDep) -> CategoryService:
    return CategoryService(
        repo=CategoryRepository(session),
    )


CategoryServiceDep = Annotated[
    CategoryService,
    Depends(get_category_service),
]
