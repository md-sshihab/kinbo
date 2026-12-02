
from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.audit_logs.repositories import AuditLogRepository
from app.modules.cart.repositories import CartRepository
from app.modules.catalog.repositories import ProductRepository
from app.modules.deliveries.repositories import DeliveryRepository
from app.modules.orders.repositories import OrderRepository
from app.modules.orders.services import OrderService
from app.modules.payments.repositories import PaymentRepository
from app.modules.notifications.repositories import NotificationRepository
from app.modules.coupons.repositories import CouponRepository
from app.modules.addresses.repositories import AddressRepository
from app.modules.shipping.repositories import ShippingRepository
from app.modules.variants.repositories import ProductVariantRepository
from app.modules.bundles.repositories import ProductBundleRepository


def get_order_service(session: SessionDep) -> OrderService:
    return OrderService(
        order_repo=OrderRepository(session),
        cart_repo=CartRepository(session),
        product_repo=ProductRepository(session),
        payment_repo=PaymentRepository(session),
        delivery_repo=DeliveryRepository(session),
        notification_repo=NotificationRepository(session),
        coupon_repo=CouponRepository(session),
        address_repo=AddressRepository(session),
        shipping_repo=ShippingRepository(session),
        variant_repo=ProductVariantRepository(session),
        bundle_repo=ProductBundleRepository(session),
        audit_repo=AuditLogRepository(session),
    )


OrderServiceDep = Annotated[
    OrderService,
    Depends(get_order_service),
]
