
from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.catalog.repositories import ProductRepository
from app.modules.variants.repositories import ProductVariantRepository
from app.modules.variants.services import ProductVariantService


def get_product_variant_repository(
    session: SessionDep,
) -> ProductVariantRepository:
    return ProductVariantRepository(session)


ProductVariantRepositoryDep = Annotated[
    ProductVariantRepository,
    Depends(get_product_variant_repository),
]


def get_product_variant_service(
    repo: ProductVariantRepositoryDep,
    session: SessionDep,
) -> ProductVariantService:
    product_repo = ProductRepository(session)
    return ProductVariantService(repo, product_repo)


ProductVariantServiceDep = Annotated[
    ProductVariantService,
    Depends(get_product_variant_service),
]
