
from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.audit_logs.repositories import AuditLogRepository
from app.modules.brands.repositories import BrandRepository
from app.modules.categories.repositories import CategoryRepository
from app.modules.catalog.repositories import ProductRepository
from app.modules.catalog.services import ProductService


def get_product_repository(session: SessionDep) -> ProductRepository:
    return ProductRepository(session)


ProductRepositoryDep = Annotated[
    ProductRepository,
    Depends(get_product_repository),
]


def get_product_service(
    repo: ProductRepositoryDep,
    session: SessionDep,
) -> ProductService:
    brand_repo = BrandRepository(session)
    category_repo = CategoryRepository(session)
    audit_repo = AuditLogRepository(session)

    return ProductService(
        repo,
        brand_repo,
        category_repo,
        audit_repo,
    )


ProductServiceDep = Annotated[
    ProductService,
    Depends(get_product_service),
]
