from uuid import UUID

from fastapi import APIRouter, status

from app.modules.users.dependencies import CurrentUserDep
from app.modules.wishlist.dependencies import WishlistServiceDep
from app.modules.wishlist.schemas import WishlistCreate, WishlistList, WishlistRead


router = APIRouter(
    prefix="/wishlist",
    tags=["Wishlist"],
)


@router.post(
    "",
    response_model=WishlistRead,
    status_code=status.HTTP_201_CREATED,
)
async def add_to_wishlist(
    data: WishlistCreate,
    current_user: CurrentUserDep,
    service: WishlistServiceDep,
) -> WishlistRead:
    return await service.add_product(
        user_id=current_user.id,
        product_id=data.product_id,
    )


@router.get(
    "",
    response_model=WishlistList,
    status_code=status.HTTP_200_OK,
)
async def get_my_wishlist(
    current_user: CurrentUserDep,
    service: WishlistServiceDep,
) -> WishlistList:
    return await service.get_my_wishlist(
        user_id=current_user.id,
    )


@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_from_wishlist(
    product_id: UUID,
    current_user: CurrentUserDep,
    service: WishlistServiceDep,
) -> None:
    await service.remove_product(
        user_id=current_user.id,
        product_id=product_id,
    )
