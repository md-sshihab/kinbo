
from fastapi import APIRouter

from app.modules.cart.controllers import router as cart_router
from app.modules.catalog.controllers import router as product_router
from app.modules.chat.controllers import router as chat_router
from app.modules.knowledge.controllers import router as knowledge_router
from app.modules.users.controllers import router as auth_router
from app.modules.orders.controllers import router as order_router
from app.modules.payments.controllers import router as payment_router
from app.modules.refunds.controllers import router as refund_router
from app.modules.returns.controllers import router as return_router
from app.modules.deliveries.controllers import router as delivery_router
from app.modules.notifications.controllers import router as notification_router
from app.modules.reviews.controllers import router as review_router
from app.modules.wishlist.controllers import router as wishlist_router
from app.modules.coupons.controllers import router as coupon_router
from app.modules.inventory.controllers import router as inventory_router
from app.modules.categories.controllers import router as category_router
from app.modules.brands.controllers import router as brand_router
from app.modules.variants.controllers import router as variant_router
from app.modules.addresses.controllers import router as address_router
from app.modules.shipping.controllers import router as shipping_router
from app.modules.media.controllers import router as media_router
from app.modules.questions.controllers import router as question_router
from app.modules.analytics.controllers import router as analytics_router
from app.modules.audit_logs.controllers import router as audit_log_router
from app.modules.recommendations.controllers import (
    router as recommendation_router,
)
from app.modules.recently_viewed.controllers import (
    router as recently_viewed_router,
)
from app.modules.bundles.controllers import router as bundles_router
from app.modules.users.admin_controllers import (
    router as admin_users_router,
)



api_router = APIRouter(prefix="/api/v1")

api_router.include_router(product_router)
api_router.include_router(chat_router)
api_router.include_router(knowledge_router)
api_router.include_router(auth_router)
api_router.include_router(cart_router)
api_router.include_router(order_router)
api_router.include_router(payment_router)
api_router.include_router(refund_router)
api_router.include_router(return_router)
api_router.include_router(delivery_router)
api_router.include_router(notification_router)
api_router.include_router(review_router)
api_router.include_router(wishlist_router)
api_router.include_router(coupon_router)
api_router.include_router(inventory_router)
api_router.include_router(category_router)
api_router.include_router(brand_router)
api_router.include_router(variant_router)
api_router.include_router(address_router)
api_router.include_router(shipping_router)
api_router.include_router(media_router)
api_router.include_router(question_router)
api_router.include_router(analytics_router)
api_router.include_router(audit_log_router)
api_router.include_router(recommendation_router)
api_router.include_router(recently_viewed_router)
api_router.include_router(bundles_router)
api_router.include_router(admin_users_router)
