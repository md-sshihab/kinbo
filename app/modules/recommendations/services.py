from uuid import UUID

from app.modules.catalog.schemas import ProductRead
from app.modules.recommendations.repositories import (
    RecommendationRepository,
)
from app.modules.recommendations.schemas import (
    RecommendationResponse,
)
from app.modules.catalog.dependencies import ProductServiceDep
from app.modules.catalog.services import ProductService



class RecommendationService:
    def __init__(
        self,
        recommendation_repo: RecommendationRepository,
        product_service: ProductService,
    ):
        self.recommendation_repo = recommendation_repo
        self.product_service = product_service

    async def _build_response(
        self,
        products,
    ) -> RecommendationResponse:
        items = await self.product_service._to_reads(products)

        return RecommendationResponse(
            items=items,
            total=len(items),
        )

    async def get_similar_products(
        self,
        product_id: UUID,
        limit: int = 10,
    ) -> RecommendationResponse:
        products = await self.recommendation_repo.get_similar_products(
            product_id,
            limit,
        )
        return await self._build_response(products)

    async def get_frequently_bought_together(
        self,
        product_id: UUID,
        limit: int = 10,
    ) -> RecommendationResponse:
        products = (
            await self.recommendation_repo.get_frequently_bought_together(
                product_id,
                limit,
            )
        )
        return await self._build_response(products)

    async def get_popular_products(
        self,
        limit: int = 10,
    ) -> RecommendationResponse:
        products = await self.recommendation_repo.get_popular_products(
            limit
        )
        return await self._build_response(products)

    async def get_personalized_products(
        self,
        user_id: UUID,
        limit: int = 10,
    ) -> RecommendationResponse:
        products = await self.recommendation_repo.get_personalized_products(
            user_id,
            limit,
        )
        return await self._build_response(products)
