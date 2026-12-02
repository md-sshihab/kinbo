
from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.catalog.repositories import ProductRepository
from app.modules.media.repositories import ProductImageRepository
from app.modules.media.services import ProductImageService
from app.modules.media.storage import LocalImageStorage


def get_product_image_repository(
    session: SessionDep,
) -> ProductImageRepository:
    return ProductImageRepository(session)


ProductImageRepositoryDep = Annotated[
    ProductImageRepository,
    Depends(get_product_image_repository),
]


def get_product_image_service(
    repo: ProductImageRepositoryDep,
    session: SessionDep,
) -> ProductImageService:
    product_repo = ProductRepository(session)
    storage = LocalImageStorage()

    return ProductImageService(
        repo=repo,
        product_repo=product_repo,
        storage=storage,
    )


ProductImageServiceDep = Annotated[
    ProductImageService,
    Depends(get_product_image_service),
]
