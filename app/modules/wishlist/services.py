from uuid import UUID

from app.core.exceptions.errors import ConflictError, NotFoundError
from app.modules.catalog.repositories import ProductRepository
from app.modules.wishlist.models import Wishlist
from app.modules.wishlist.repositories import WishlistRepository
from app.modules.wishlist.schemas import WishlistList, WishlistRead


class WishlistService:
    def __init__(
        self,
        wishlist_repo: WishlistRepository,
        product_repo: ProductRepository,
    ) -> None:
        self.wishlist_repo = wishlist_repo
        self.product_repo = product_repo

    async def add_product(
        self,
        user_id: UUID,
        product_id: UUID,
    ) -> WishlistRead:
        product = await self.product_repo.get_by_id(product_id)

        if product is None:
            raise NotFoundError("Product", str(product_id))

        existing = await self.wishlist_repo.get_by_user_and_product(
            user_id,
            product_id,
        )

        if existing is not None:
            raise ConflictError("Wishlist", str(product_id))

        wishlist = Wishlist(
            user_id=user_id,
            product_id=product_id,
        )

        wishlist = await self.wishlist_repo.create(wishlist)

        return WishlistRead.model_validate(wishlist)

    async def remove_product(
        self,
        user_id: UUID,
        product_id: UUID,
    ) -> None:
        wishlist = await self.wishlist_repo.get_by_user_and_product(
            user_id,
            product_id,
        )

        if wishlist is None:
            raise NotFoundError("Wishlist item", str(product_id))

        await self.wishlist_repo.delete(wishlist)

    async def get_my_wishlist(
        self,
        user_id: UUID,
    ) -> WishlistList:
        items, total = await self.wishlist_repo.get_by_user(user_id)

        return WishlistList(
            items=[
                WishlistRead.model_validate(item)
                for item in items
            ],
            total=total,
        )
