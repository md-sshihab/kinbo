from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.modules.bundles.repositories import ProductBundleRepository


def get_bundle_repository(
    session: AsyncSession = Depends(get_session),  # noqa: B008
) -> ProductBundleRepository:
    return ProductBundleRepository(session)


ProductBundleRepositoryDep = Annotated[
    ProductBundleRepository,
    Depends(get_bundle_repository),
]

from app.modules.bundles.services import ProductBundleService
from app.modules.catalog.dependencies import (
    ProductRepositoryDep,
    ProductServiceDep,
)


def get_product_bundle_service(
    bundle_repo: ProductBundleRepositoryDep,
    product_repo: ProductRepositoryDep,
    product_service: ProductServiceDep,
) -> ProductBundleService:
    return ProductBundleService(
        bundle_repo,
        product_repo,
        product_service,
    )


ProductBundleServiceDep = Annotated[
    ProductBundleService,
    Depends(get_product_bundle_service),
]
