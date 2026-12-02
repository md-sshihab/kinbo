from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.brands.repositories import BrandRepository
from app.modules.brands.services import BrandService


def get_brand_service(session: SessionDep) -> BrandService:
    return BrandService(
        repo=BrandRepository(session),
    )


BrandServiceDep = Annotated[
    BrandService,
    Depends(get_brand_service),
]
