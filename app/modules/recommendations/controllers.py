from uuid import UUID

from fastapi import APIRouter, Query

from app.modules.recommendations.dependencies import (
    RecommendationServiceDep,
)
from app.modules.recommendations.schemas import (
    RecommendationResponse,
)
from app.modules.users.dependencies import CurrentUserDep


router = APIRouter(
    prefix="/recommendations",
    tags=["Recommendations"],
)


@router.get(
    "/products/{product_id}/similar",
    response_model=RecommendationResponse,
)
async def get_similar_products(
    product_id: UUID,
    service: RecommendationServiceDep,
    limit: int = Query(default=10, ge=1, le=50),
):
    return await service.get_similar_products(
        product_id,
        limit,
    )


@router.get(
    "/products/{product_id}/frequently-bought-together",
    response_model=RecommendationResponse,
)
async def get_frequently_bought_together(
    product_id: UUID,
    service: RecommendationServiceDep,
    limit: int = Query(default=10, ge=1, le=50),
):
    return await service.get_frequently_bought_together(
        product_id,
        limit,
    )


@router.get(
    "/popular",
    response_model=RecommendationResponse,
)
async def get_popular_products(
    service: RecommendationServiceDep,
    limit: int = Query(default=10, ge=1, le=50),
):
    return await service.get_popular_products(limit)


@router.get(
    "/personalized",
    response_model=RecommendationResponse,
)
async def get_personalized_products(
    current_user: CurrentUserDep,
    service: RecommendationServiceDep,
    limit: int = Query(default=10, ge=1, le=50),
):
    return await service.get_personalized_products(
        current_user.id,
        limit,
    )
