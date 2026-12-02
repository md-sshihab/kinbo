from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.catalog.repositories import ProductRepository
from app.modules.wishlist.repositories import WishlistRepository
from app.modules.wishlist.services import WishlistService


def get_wishlist_service(session: SessionDep) -> WishlistService:
    return WishlistService(
        wishlist_repo=WishlistRepository(session),
        product_repo=ProductRepository(session),
    )


WishlistServiceDep = Annotated[
    WishlistService,
    Depends(get_wishlist_service),
]
