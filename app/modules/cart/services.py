
from uuid import UUID

from app.core.exceptions.errors import ConflictError, NotFoundError
from app.modules.cart.models import Cart, CartItem
from app.modules.cart.repositories import CartRepository
from app.modules.cart.schemas import CartItemRead, CartRead
from app.modules.catalog.repositories import ProductRepository
from app.modules.variants.repositories import ProductVariantRepository
from decimal import Decimal, ROUND_HALF_UP
from app.modules.bundles.repositories import ProductBundleRepository


class CartService:
    """Business rules for shopping cart operations."""

    def __init__(
        self,
        cart_repo: CartRepository,
        product_repo: ProductRepository,
        variant_repo: ProductVariantRepository,
        bundle_repo: ProductBundleRepository,
    ) -> None:
        self.cart_repo = cart_repo
        self.product_repo = product_repo
        self.variant_repo = variant_repo
        self.bundle_repo = bundle_repo

    @staticmethod
    def _money(value: Decimal) -> Decimal:
        return value.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

    async def _get_or_create_cart(self, user_id: UUID) -> Cart:
        cart = await self.cart_repo.get_by_user_id(user_id)

        if cart is None:
            cart = Cart(user_id=user_id)
            cart = await self.cart_repo.create(cart)

        return cart

    def _to_cart_read(self, cart: Cart) -> CartRead:
        items = []

        for item in cart.items:
            if item.bundle is not None:
                bundle = item.bundle

                bundle_subtotal = sum(
                    (
                        bundle_item.product.price * bundle_item.quantity
                        for bundle_item in bundle.items
                    ),
                    Decimal("0.00"),
                )

                if bundle.discount_type.value == "percentage":
                    discount = (
                        bundle_subtotal
                        * bundle.discount_value
                        / Decimal("100")
                    )
                else:
                    discount = bundle.discount_value

                discount = self._money(
                    min(discount, bundle_subtotal)
                )
                unit_price = self._money(
                    bundle_subtotal - discount
                )

                items.append(
                    CartItemRead(
                        id=item.id,
                        product_id=None,
                        variant_id=None,
                        variant_name=None,
                        variant_sku=None,
                        variant_attributes=None,
                        product_name=None,
                        product_slug=None,
                        bundle_id=bundle.id,
                        bundle_name=bundle.name,
                        bundle_discount_type=bundle.discount_type.value,
                        bundle_discount_value=bundle.discount_value,
                        unit_price=unit_price,
                        quantity=item.quantity,
                        subtotal=unit_price * item.quantity,
                    )
                )

            else:
                unit_price = (
                    item.variant.price
                    if item.variant
                    else item.product.price
                )

                items.append(
                    CartItemRead(
                        id=item.id,
                        product_id=item.product_id,
                        variant_id=item.variant_id,
                        variant_name=(
                            item.variant.name if item.variant else None
                        ),
                        variant_sku=(
                            item.variant.sku if item.variant else None
                        ),
                        variant_attributes=(
                            item.variant.attributes if item.variant else None
                        ),
                        product_name=item.product.name,
                        product_slug=item.product.slug,
                        bundle_id=None,
                        bundle_name=None,
                        bundle_discount_type=None,
                        bundle_discount_value=None,
                        unit_price=unit_price,
                        quantity=item.quantity,
                        subtotal=unit_price * item.quantity,
                    )
                )

        return CartRead(
            id=cart.id,
            items=items,
            total_items=sum(item.quantity for item in items),
            total_price=sum(
                (item.subtotal for item in items),
                Decimal("0.00"),
            ),
        )

    async def _reload_cart(self, user_id: UUID) -> Cart:
        cart = await self.cart_repo.get_by_user_id(user_id)

        if cart is None:
            raise NotFoundError("Cart", str(user_id))

        return cart

    async def get_cart(self, user_id: UUID) -> CartRead:
        await self._get_or_create_cart(user_id)
        cart = await self._reload_cart(user_id)
        return self._to_cart_read(cart)

    async def add_item(
        self,
        user_id: UUID,
        product_id: UUID,
        quantity: int,
        variant_id: UUID | None = None,
    ) -> CartRead:
        cart = await self._get_or_create_cart(user_id)

        product = await self.product_repo.get_by_id(product_id)

        if product is None:
            raise NotFoundError("Product", str(product_id))

        variant = None

        if variant_id is not None:
            variant = await self.variant_repo.get_by_id(variant_id)

            if variant is None or variant.product_id != product_id:
                raise NotFoundError("Product variant", str(variant_id))

            if not variant.is_active:
                raise ConflictError("Product variant is inactive", variant.name)

            available_stock = variant.stock
            item_name = variant.name
        else:
            available_stock = product.stock
            item_name = product.name

        if available_stock <= 0:
            raise ConflictError("Product out of stock", item_name)

        existing_item = await self.cart_repo.get_item(
            cart.id,
            product_id,
            variant_id,
        )

        new_quantity = quantity

        if existing_item is not None:
            new_quantity += existing_item.quantity

        if new_quantity > available_stock:
            raise ConflictError("Insufficient stock", item_name)

        if existing_item is not None:
            existing_item.quantity = new_quantity
            await self.cart_repo.db_session.flush()
        else:
            item = CartItem(
                cart_id=cart.id,
                product_id=product.id,
                variant_id=variant_id,
                quantity=quantity,
            )
            await self.cart_repo.add_item(item)

        cart = await self._reload_cart(user_id)
        return self._to_cart_read(cart)


    async def add_bundle(
        self,
        user_id: UUID,
        bundle_id: UUID,
        quantity: int,
    ) -> CartRead:
        cart = await self._get_or_create_cart(user_id)

        bundle = await self.bundle_repo.get_by_id(bundle_id)

        if bundle is None or not bundle.is_active:
            raise NotFoundError("Active bundle", str(bundle_id))

        if len(bundle.items) < 2:
            raise ConflictError("Invalid bundle", bundle.name)

        for bundle_item in bundle.items:
            required_stock = bundle_item.quantity * quantity
            product = bundle_item.product

            if product.stock < required_stock:
                raise ConflictError(
                    "Insufficient stock for bundle product",
                    product.name,
                )

        existing_item = await self.cart_repo.get_bundle_item(
            cart.id,
            bundle_id,
        )

        new_quantity = quantity

        if existing_item is not None:
            new_quantity += existing_item.quantity

        for bundle_item in bundle.items:
            required_stock = bundle_item.quantity * new_quantity

            if bundle_item.product.stock < required_stock:
                raise ConflictError(
                    "Insufficient stock for bundle product",
                    bundle_item.product.name,
                )

        if existing_item is not None:
            existing_item.quantity = new_quantity
            await self.cart_repo.db_session.flush()
        else:
            item = CartItem(
                cart_id=cart.id,
                bundle_id=bundle.id,
                product_id=None,
                variant_id=None,
                quantity=quantity,
            )
            await self.cart_repo.add_item(item)

        cart = await self._reload_cart(user_id)
        return self._to_cart_read(cart)


    async def update_item(
        self,
        user_id: UUID,
        item_id: UUID,
        quantity: int,
    ) -> CartRead:
        cart = await self._get_or_create_cart(user_id)

        item = await self.cart_repo.get_item_by_id(
            cart.id,
            item_id,
        )

        if item is None:
            raise NotFoundError("Cart item", str(item_id))

        if item.bundle is not None:
            for bundle_item in item.bundle.items:
                required_stock = bundle_item.quantity * quantity

                if bundle_item.product.stock < required_stock:
                    raise ConflictError(
                        "Insufficient stock for bundle product",
                        bundle_item.product.name,
                    )

        else:
            if item.variant:
                available_stock = item.variant.stock
                item_name = item.variant.name
            else:
                available_stock = item.product.stock
                item_name = item.product.name

            if quantity > available_stock:
                raise ConflictError(
                    "Insufficient stock",
                    item_name,
                )

        item.quantity = quantity
        await self.cart_repo.db_session.flush()

        cart = await self._reload_cart(user_id)
        return self._to_cart_read(cart)

    async def remove_item(
        self,
        user_id: UUID,
        item_id: UUID,
    ) -> CartRead:
        cart = await self._get_or_create_cart(user_id)

        item = await self.cart_repo.get_item_by_id(
            cart.id,
            item_id,
        )

        if item is None:
            raise NotFoundError("Cart item", str(item_id))

        await self.cart_repo.delete_item(item)

        cart = await self._reload_cart(user_id)
        return self._to_cart_read(cart)
