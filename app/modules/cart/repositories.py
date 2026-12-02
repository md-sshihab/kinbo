
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from app.modules.cart.models import Cart, CartItem
from app.modules.bundles.models import ProductBundle, BundleItem

class CartRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def get_by_user_id(self, user_id: UUID) -> Cart | None:
        stmt = (
            select(Cart)
            .where(Cart.user_id == user_id)
            .options(
                selectinload(Cart.items)
                .joinedload(CartItem.bundle)
                .selectinload(ProductBundle.items)
                .joinedload(BundleItem.product),
            )
            .execution_options(populate_existing=True)
        )
        return await self.db_session.scalar(stmt)

    async def get_by_user_id_for_update(
        self,
        user_id: UUID,
    ) -> Cart | None:
        stmt = (
            select(Cart)
            .where(Cart.user_id == user_id)
            .options(
                selectinload(Cart.items).joinedload(CartItem.product),
                selectinload(Cart.items).joinedload(CartItem.variant),
                selectinload(Cart.items)
                .joinedload(CartItem.bundle)
                .selectinload(ProductBundle.items)
                .joinedload(BundleItem.product),
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return await self.db_session.scalar(stmt)

    async def create(self, cart: Cart) -> Cart:
        self.db_session.add(cart)
        await self.db_session.flush()
        return cart

    async def get_item(
        self,
        cart_id: UUID,
        product_id: UUID,
        variant_id: UUID | None = None,
    ) -> CartItem | None:
        stmt = (
            select(CartItem)
            .where(
                CartItem.cart_id == cart_id,
                CartItem.product_id == product_id,
                CartItem.variant_id == variant_id,
            )
            .options(
                joinedload(CartItem.product),
                joinedload(CartItem.variant),
            )
        )
        return await self.db_session.scalar(stmt)

    async def get_bundle_item(
        self,
        cart_id: UUID,
        bundle_id: UUID,
    ) -> CartItem | None:
        stmt = (
            select(CartItem)
            .where(
                CartItem.cart_id == cart_id,
                CartItem.bundle_id == bundle_id,
            )
            .options(
                joinedload(CartItem.bundle)
                .selectinload(ProductBundle.items)
                .joinedload(BundleItem.product),
            )
        )
        return await self.db_session.scalar(stmt)


    async def get_item_by_id(
        self,
        cart_id: UUID,
        item_id: UUID,
    ) -> CartItem | None:
        stmt = (
            select(CartItem)
            .where(
                CartItem.cart_id == cart_id,
                CartItem.id == item_id,
            )
            .options(
                joinedload(CartItem.product),
                joinedload(CartItem.variant),
                joinedload(CartItem.bundle)
                .selectinload(ProductBundle.items)
                .joinedload(BundleItem.product),
            )
        )
        return await self.db_session.scalar(stmt)

    async def add_item(self, item: CartItem) -> CartItem:
        self.db_session.add(item)
        await self.db_session.flush()
        return item

    async def delete_item(self, item: CartItem) -> None:
        await self.db_session.delete(item)
        await self.db_session.flush()
