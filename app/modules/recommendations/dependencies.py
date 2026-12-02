from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.catalog.dependencies import ProductServiceDep
from app.modules.recommendations.repositories import (
    RecommendationRepository,
)
from app.modules.recommendations.services import (
    RecommendationService,
)


def get_recommendation_service(
    session: SessionDep,
    product_service: ProductServiceDep,
) -> RecommendationService:
    return RecommendationService(
        recommendation_repo=RecommendationRepository(session),
        product_service=product_service,
    )


RecommendationServiceDep = Annotated[
    RecommendationService,
    Depends(get_recommendation_service),
]
