from uuid import UUID

from fastapi import APIRouter, Query, status

from app.modules.recently_viewed.dependencies import (
    RecentlyViewedServiceDep,
)
from app.modules.recently_viewed.schemas import (
    RecentlyViewedList,
    RecentlyViewedRead,
)
from app.modules.users.dependencies import CurrentUserDep


router = APIRouter(
    prefix="/recently-viewed",
    tags=["Recently Viewed Products"],
)


@router.post(
    "/{product_id}",
    response_model=RecentlyViewedRead,
    status_code=status.HTTP_200_OK,
)
async def track_product_view(
    product_id: UUID,
    current_user: CurrentUserDep,
    service: RecentlyViewedServiceDep,
) -> RecentlyViewedRead:
    return await service.track_view(
        user_id=current_user.id,
        product_id=product_id,
    )


@router.get(
    "",
    response_model=RecentlyViewedList,
    status_code=status.HTTP_200_OK,
)
async def get_recently_viewed(
    current_user: CurrentUserDep,
    service: RecentlyViewedServiceDep,
    limit: int = Query(default=20, ge=1, le=100),
) -> RecentlyViewedList:
    return await service.get_recently_viewed(
        user_id=current_user.id,
        limit=limit,
    )


@router.delete(
    "",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def clear_recently_viewed(
    current_user: CurrentUserDep,
    service: RecentlyViewedServiceDep,
) -> None:
    await service.clear_history(
        user_id=current_user.id,
    )
