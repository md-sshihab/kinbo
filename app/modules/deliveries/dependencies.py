
from app.db.session import SessionDep
from app.modules.deliveries.repositories import DeliveryRepository
from app.modules.deliveries.services import DeliveryService
from app.modules.orders.repositories import OrderRepository
from app.modules.notifications.repositories import NotificationRepository
from app.modules.audit_logs.repositories import AuditLogRepository


def get_delivery_service(session: SessionDep) -> DeliveryService:
    return DeliveryService(
        delivery_repo=DeliveryRepository(session),
        order_repo=OrderRepository(session),
        notification_repo=NotificationRepository(session),
        audit_repo=AuditLogRepository(session),
    )
