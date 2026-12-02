
from uuid import UUID
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

from app.core.exceptions.errors import ConflictError, NotFoundError
from app.modules.addresses.repositories import AddressRepository
from app.modules.audit_logs.repositories import AuditLogRepository
from app.modules.cart.repositories import CartRepository
from app.modules.catalog.repositories import ProductRepository
from app.modules.coupons.models import CouponUsage, DiscountType
from app.modules.coupons.repositories import CouponRepository
from app.modules.deliveries.repositories import DeliveryRepository
from app.modules.notifications.models import Notification, NotificationType
from app.modules.notifications.repositories import NotificationRepository
from app.modules.orders.models import Order, OrderItem, OrderStatus
from app.modules.orders.repositories import OrderRepository
from app.modules.orders.schemas import (
    OrderCreate,
    OrderItemRead,
    OrderList,
    OrderRead,
)
from app.modules.payments.models import PaymentMethod, PaymentStatus
from app.modules.payments.repositories import PaymentRepository
from app.modules.shipping.repositories import ShippingRepository
from app.modules.variants.repositories import ProductVariantRepository
from app.modules.bundles.repositories import ProductBundleRepository


class OrderService:
    def __init__(
        self,
        order_repo: OrderRepository,
        cart_repo: CartRepository,
        product_repo: ProductRepository,
        payment_repo: PaymentRepository,
        delivery_repo: DeliveryRepository,
        notification_repo: NotificationRepository,
        coupon_repo: CouponRepository,
        address_repo: AddressRepository,
        shipping_repo: ShippingRepository,
        variant_repo: ProductVariantRepository,
        bundle_repo: ProductBundleRepository,
        audit_repo: AuditLogRepository,
    ) -> None:
        self.order_repo = order_repo
        self.cart_repo = cart_repo
        self.product_repo = product_repo
        self.payment_repo = payment_repo
        self.delivery_repo = delivery_repo
        self.notification_repo = notification_repo
        self.coupon_repo = coupon_repo
        self.address_repo = address_repo
        self.shipping_repo = shipping_repo
        self.variant_repo = variant_repo
        self.bundle_repo = bundle_repo
        self.audit_repo = audit_repo

    def _to_read(self, order: Order) -> OrderRead:
        items = [
            OrderItemRead(
                id=item.id,
                product_id=item.product_id,
                variant_id=item.variant_id,
                variant_name=item.variant_name,
                variant_sku=item.variant_sku,
                bundle_id=item.bundle_id,
                bundle_name=item.bundle_name,
                product_name=item.product_name,
                quantity=item.quantity,
                unit_price=item.unit_price,
                subtotal=item.unit_price * item.quantity,
            )
            for item in order.items
        ]

        return OrderRead(
            id=order.id,
            user_id=order.user_id,
            status=order.status,
            total_amount=order.total_amount,
            coupon_id=order.coupon_id,
            coupon_code=order.coupon_code,
            discount_amount=order.discount_amount,
            bundle_discount_amount=order.bundle_discount_amount,
            shipping_amount=order.shipping_amount,
            shipping_zone_name=order.shipping_zone_name,
            shipping_address=order.shipping_address,
            items=items,
            created_at=order.created_at,
        )

    async def create_order(
        self,
        user_id: UUID,
        data: OrderCreate,
    ) -> OrderRead:
        cart = await self.cart_repo.get_by_user_id_for_update(user_id)

        if cart is None or not cart.items:
            raise ConflictError("Cart", "Cart is empty")

        address = await self.address_repo.get_by_id(data.address_id)

        if address is None or address.user_id != user_id:
            raise NotFoundError("Address", str(data.address_id))

        shipping_area = await self.shipping_repo.get_area_by_name(
            address.city
        )

        if shipping_area is None or not shipping_area.zone.is_active:
            raise ConflictError(
                "Shipping area unavailable",
                address.city,
            )

        shipping_rate = shipping_area.zone.rate

        if shipping_rate is None:
            raise ConflictError(
                "Shipping rate not configured",
                shipping_area.zone.name,
            )

        shipping_address = ", ".join(
            part
            for part in [
                address.full_name,
                address.phone,
                address.address_line,
                address.city,
                address.postal_code,
                address.country,
            ]
            if part
        )

        coupon = None
        discount_amount = Decimal("0.00")

        if data.coupon_code:
            coupon = await self.coupon_repo.get_by_code_for_update(
                data.coupon_code.strip().upper()
            )

            if coupon is None:
                raise NotFoundError("Coupon", data.coupon_code)

            now = datetime.now(timezone.utc)

            if not coupon.is_active:
                raise ConflictError("Inactive coupon", coupon.code)

            if now < coupon.starts_at or now >= coupon.expires_at:
                raise ConflictError(
                    "Expired or unavailable coupon",
                    coupon.code,
                )

            if (
                coupon.usage_limit is not None
                and coupon.usage_count >= coupon.usage_limit
            ):
                raise ConflictError(
                    "Coupon usage limit reached",
                    coupon.code,
                )

        order_items = []
        subtotal_amount = Decimal("0.00")
        bundle_discount_amount = Decimal("0.00")

        for cart_item in cart.items:

                # Bundle cart item
                if cart_item.bundle_id is not None:
                    bundle = await self.bundle_repo.get_by_id_for_update(
                        cart_item.bundle_id
                    )

                    if bundle is None or not bundle.is_active:
                        raise ConflictError(
                            "Inactive or unavailable bundle",
                            str(cart_item.bundle_id),
                        )

                    if len(bundle.items) < 2:
                        raise ConflictError(
                            "Invalid bundle",
                            bundle.name,
                        )

                    bundle_subtotal = Decimal("0.00")

                    for bundle_item in bundle.items:
                        product = await self.product_repo.get_by_id_for_update(
                            bundle_item.product_id
                        )

                        if product is None:
                            raise NotFoundError(
                                "Product",
                                str(bundle_item.product_id),
                            )

                        if not product.is_active:
                            raise ConflictError(
                                "Inactive product",
                                product.name,
                            )

                        required_quantity = (
                            bundle_item.quantity * cart_item.quantity
                        )

                        if product.stock < required_quantity:
                            raise ConflictError(
                                "Insufficient stock",
                                product.name,
                            )

                        product.stock -= required_quantity

                        order_items.append(
                            OrderItem(
                                product_id=product.id,
                                variant_id=None,
                                variant_name=None,
                                variant_sku=None,
                                bundle_id=bundle.id,
                                bundle_name=bundle.name,
                                product_name=product.name,
                                quantity=required_quantity,
                                unit_price=product.price,
                            )
                        )

                        bundle_subtotal += (
                            product.price * required_quantity
                        )

                    if bundle.discount_type.value == "percentage":
                        bundle_discount = (
                            bundle_subtotal
                            * bundle.discount_value
                            / Decimal("100")
                        )
                    else:
                        bundle_discount = (
                            bundle.discount_value * cart_item.quantity
                        )

                    bundle_discount = min(
                        bundle_discount,
                        bundle_subtotal,
                    ).quantize(
                        Decimal("0.01"),
                        rounding=ROUND_HALF_UP,
                    )

                    bundle_discount_amount += bundle_discount
                    subtotal_amount += bundle_subtotal

                # Normal product or variant cart item
                else:
                    product = await self.product_repo.get_by_id_for_update(
                        cart_item.product_id
                    )

                    if product is None:
                        raise NotFoundError(
                            "Product",
                            str(cart_item.product_id),
                        )

                    variant = None

                    if cart_item.variant_id is not None:
                        variant = await self.variant_repo.get_by_id_for_update(
                            cart_item.variant_id
                        )

                        if variant is None or variant.product_id != product.id:
                            raise NotFoundError(
                                "Product variant",
                                str(cart_item.variant_id),
                            )

                        if not variant.is_active:
                            raise ConflictError(
                                "Inactive variant",
                                variant.name,
                            )

                        if variant.stock < cart_item.quantity:
                            raise ConflictError(
                                "Insufficient stock",
                                variant.name,
                            )

                        variant.stock -= cart_item.quantity
                        unit_price = variant.price

                    else:
                        if product.stock < cart_item.quantity:
                            raise ConflictError(
                                "Insufficient stock",
                                product.name,
                            )

                        product.stock -= cart_item.quantity
                        unit_price = product.price

                    order_items.append(
                        OrderItem(
                            product_id=product.id,
                            variant_id=variant.id if variant else None,
                            variant_name=variant.name if variant else None,
                            variant_sku=variant.sku if variant else None,
                            bundle_id=None,
                            bundle_name=None,
                            product_name=product.name,
                            quantity=cart_item.quantity,
                            unit_price=unit_price,
                        )
                    )

                    subtotal_amount += unit_price * cart_item.quantity

        bundle_discount_amount = bundle_discount_amount.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

        coupon_base_amount = subtotal_amount - bundle_discount_amount

        if coupon is not None:
            if coupon_base_amount < coupon.min_order_amount:
                raise ConflictError(
                    "Minimum order amount not reached",
                    coupon.code,
                )

            if coupon.discount_type == DiscountType.PERCENTAGE:
                discount_amount = (
                    coupon_base_amount
                    * coupon.discount_value
                    / Decimal("100")
                )
            else:
                discount_amount = coupon.discount_value

            if coupon.max_discount_amount is not None:
                discount_amount = min(
                    discount_amount,
                    coupon.max_discount_amount,
                )

            discount_amount = min(
                discount_amount,
                coupon_base_amount,
            )

            discount_amount = discount_amount.quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP,
            )

        shipping_amount = shipping_rate.shipping_fee

        discounted_amount = (
            subtotal_amount
            - bundle_discount_amount
            - discount_amount
        )

        if (
            shipping_rate.free_shipping_threshold is not None
            and discounted_amount >= shipping_rate.free_shipping_threshold
        ):
            shipping_amount = Decimal("0.00")

        total_amount = discounted_amount + shipping_amount

        order = Order(
            user_id=user_id,
            shipping_address=shipping_address,
            total_amount=total_amount,
            coupon_id=coupon.id if coupon else None,
            coupon_code=coupon.code if coupon else None,
            discount_amount=discount_amount,
            bundle_discount_amount=bundle_discount_amount,
            shipping_amount=shipping_amount,
            shipping_zone_name=shipping_area.zone.name,
            status=OrderStatus.PENDING,
            items=order_items,
        )

        await self.order_repo.create(order)

        if coupon is not None:
            coupon.usage_count += 1

            await self.coupon_repo.create_usage(
                CouponUsage(
                    coupon_id=coupon.id,
                    user_id=user_id,
                    order_id=order.id,
                )
            )

        for cart_item in list(cart.items):
            await self.cart_repo.delete_item(cart_item)

        saved_order = await self.order_repo.get_by_id(order.id)

        if saved_order is None:
            raise NotFoundError("Order", str(order.id))

        # Audit log: Order created by customer
        await self.audit_repo.create(
            {
                "admin_id": None,
                "action": "CREATE",
                "resource_type": "ORDER",
                "resource_id": str(saved_order.id),
                "description": f"Customer created order {saved_order.id}",
                "new_values": {
                    "user_id": str(user_id),
                    "status": saved_order.status.value,
                    "total_amount": str(saved_order.total_amount),
                    "discount_amount": str(saved_order.discount_amount),
                    "bundle_discount_amount": str(
                        saved_order.bundle_discount_amount
                    ),
                    "shipping_amount": str(saved_order.shipping_amount),
                    "coupon_code": saved_order.coupon_code,
                    "item_count": len(saved_order.items),
                },
            }
        )

        return self._to_read(saved_order)

    async def get_order(
        self,
        order_id: UUID,
        user_id: UUID,
        is_admin: bool = False,
    ) -> OrderRead:
        if is_admin:
            order = await self.order_repo.get_by_id(order_id)
        else:
            order = await self.order_repo.get_by_id_for_user(
                order_id,
                user_id,
            )

        if order is None:
            raise NotFoundError("Order", str(order_id))

        return self._to_read(order)

    async def get_my_orders(
        self,
        user_id: UUID,
        page: int = 1,
        page_size: int = 10,
    ) -> OrderList:
        orders, total = await self.order_repo.get_by_user(
            user_id,
            page,
            page_size,
        )

        return OrderList(
            items=[self._to_read(order) for order in orders],
            total=total,
            page=page,
            page_size=page_size,
        )

    async def get_all_orders(
        self,
        page: int = 1,
        page_size: int = 10,
    ) -> OrderList:
        orders, total = await self.order_repo.get_all(
            page,
            page_size,
        )

        return OrderList(
            items=[self._to_read(order) for order in orders],
            total=total,
            page=page,
            page_size=page_size,
        )

    async def update_status(
        self,
        order_id: UUID,
        status: OrderStatus,
        admin_id: UUID,
    ) -> OrderRead:
        payment = await self.payment_repo.get_by_order_id_for_update(
            order_id
        )

        order = await self.order_repo.get_by_id_for_update(order_id)

        if order is None:
            raise NotFoundError("Order", str(order_id))

        old_status = order.status

        allowed_transitions = {
            OrderStatus.PENDING: {
                OrderStatus.CONFIRMED,
                OrderStatus.CANCELLED,
            },
            OrderStatus.CONFIRMED: {
                OrderStatus.PROCESSING,
                OrderStatus.CANCELLED,
            },
            OrderStatus.PROCESSING: {
                OrderStatus.SHIPPED,
                OrderStatus.CANCELLED,
            },
            OrderStatus.SHIPPED: {
                OrderStatus.DELIVERED,
            },
            OrderStatus.DELIVERED: set(),
            OrderStatus.CANCELLED: set(),
        }

        if status not in allowed_transitions[order.status]:
            raise ConflictError(
                "Invalid order status transition",
                f"{order.status.value} -> {status.value}",
            )

        if status == OrderStatus.CANCELLED:
            delivery = await self.delivery_repo.get_by_order_id(order_id)

            if delivery is not None:
                raise ConflictError(
                    "Order",
                    "Cannot cancel an order after delivery has been created.",
                )

            if payment is not None:
                if payment.method == PaymentMethod.ONLINE:
                    if payment.status == PaymentStatus.PENDING:
                        raise ConflictError(
                            "Order",
                            "Cannot cancel an order with a pending online payment. Resolve the payment first.",
                        )

                    if payment.status == PaymentStatus.PAID:
                        raise ConflictError(
                            "Order",
                            "Cannot cancel an order with a paid online payment. Complete the refund first.",
                        )

            for item in order.items:
                product = (
                    await self.product_repo.get_by_id_for_stock_for_update(
                        item.product_id
                    )
                )

                if product is not None:
                    if item.variant_id is not None:
                        variant = await self.variant_repo.get_by_id_for_update(
                            item.variant_id
                        )
                        if variant is not None:
                            variant.stock += item.quantity
                    else:
                        product.stock += item.quantity

        order.status = status

        if status == OrderStatus.CONFIRMED:
            await self.notification_repo.create(
                Notification(
                    user_id=order.user_id,
                    notification_type=NotificationType.ORDER_CONFIRMED,
                    title="Order confirmed",
                    message=f"Your order {order.id} has been confirmed.",
                )
            )

        await self.order_repo.save(order)

        # Audit log: Admin changed order status
        action = (
            "CANCEL"
            if status == OrderStatus.CANCELLED
            else "STATUS_CHANGE"
        )

        await self.audit_repo.create(
            {
                "admin_id": admin_id,
                "action": action,
                "resource_type": "ORDER",
                "resource_id": str(order.id),
                "description": (
                    f"Admin changed order {order.id} status "
                    f"from {old_status.value} to {status.value}"
                ),
                "old_values": {
                    "status": old_status.value,
                },
                "new_values": {
                    "status": status.value,
                },
            }
        )

        return self._to_read(order)
