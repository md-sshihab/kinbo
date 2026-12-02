from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.catalog.dependencies import (
    ProductRepositoryDep,
    ProductServiceDep,
)
from app.modules.recently_viewed.repositories import (
    RecentlyViewedRepository,
)
from app.modules.recently_viewed.services import (
    RecentlyViewedService,
)


def get_recently_viewed_repository(
    session: SessionDep,
) -> RecentlyViewedRepository:
    return RecentlyViewedRepository(session)


RecentlyViewedRepositoryDep = Annotated[
    RecentlyViewedRepository,
    Depends(get_recently_viewed_repository),
]


def get_recently_viewed_service(
    recently_viewed_repo: RecentlyViewedRepositoryDep,
    product_repo: ProductRepositoryDep,
    product_service: ProductServiceDep,
) -> RecentlyViewedService:
    return RecentlyViewedService(
        recently_viewed_repo=recently_viewed_repo,
        product_repo=product_repo,
        product_service=product_service,
    )


RecentlyViewedServiceDep = Annotated[
    RecentlyViewedService,
    Depends(get_recently_viewed_service),
]
