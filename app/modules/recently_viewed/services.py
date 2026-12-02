from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func

from app.modules.catalog.repositories import ProductRepository
from app.modules.catalog.services import ProductService
from app.modules.recently_viewed.repositories import (
    RecentlyViewedRepository,
)
from app.modules.recently_viewed.schemas import (
    RecentlyViewedList,
    RecentlyViewedRead,
)


class RecentlyViewedService:
    def __init__(
        self,
        recently_viewed_repo: RecentlyViewedRepository,
        product_repo: ProductRepository,
        product_service: ProductService,
    ):
        self.recently_viewed_repo = recently_viewed_repo
        self.product_repo = product_repo
        self.product_service = product_service

    async def track_view(
        self,
        user_id: UUID,
        product_id: UUID,
    ) -> RecentlyViewedRead:
        product = await self.product_repo.get_by_id(product_id)

        if product is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found",
            )

        viewed_product = (
            await self.recently_viewed_repo.get_by_user_and_product(
                user_id,
                product_id,
            )
        )

        if viewed_product is None:
            viewed_product = await self.recently_viewed_repo.create({
                "user_id": user_id,
                "product_id": product_id,
            })
        else:
            viewed_product.view_count += 1
            viewed_product.viewed_at = func.now()

            await self.recently_viewed_repo.save(
                viewed_product
            )

        return RecentlyViewedRead(
            id=viewed_product.id,
            product_id=product.id,
            viewed_at=viewed_product.viewed_at,
            view_count=viewed_product.view_count,
            product=await self.product_service._to_read(product),
        )


    async def get_recently_viewed(
        self,
        user_id: UUID,
        limit: int = 20,
    ) -> RecentlyViewedList:
        viewed_products = await self.recently_viewed_repo.get_by_user(
            user_id=user_id,
            limit=limit,
        )

        items = []

        for viewed_product in viewed_products:
            items.append(
                RecentlyViewedRead(
                    id=viewed_product.id,
                    product_id=viewed_product.product_id,
                    viewed_at=viewed_product.viewed_at,
                    view_count=viewed_product.view_count,
                    product=await self.product_service._to_read(
                        viewed_product.product
                    ),
                )
            )

        return RecentlyViewedList(
            items=items,
            total=len(items),
        )

    async def clear_history(
        self,
        user_id: UUID,
    ) -> None:
        await self.recently_viewed_repo.clear_by_user(user_id)
