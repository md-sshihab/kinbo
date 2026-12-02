
from datetime import datetime, timezone
from uuid import UUID

from app.core.exceptions.errors import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.modules.deliveries.models import (
    Delivery,
    DeliveryStatus,
    DeliveryTrackingEvent,
)
from app.modules.deliveries.repositories import DeliveryRepository
from app.modules.deliveries.schemas import (
    DeliveryAssign,
    DeliveryCreate,
    DeliveryList,
    DeliveryRead,
    DeliveryTrackingEventRead,
)

from app.modules.orders.models import OrderStatus
from app.modules.orders.repositories import OrderRepository
from app.modules.notifications.repositories import NotificationRepository
from app.modules.notifications.models import Notification, NotificationType
from app.modules.audit_logs.repositories import AuditLogRepository


class DeliveryService:
    def __init__(
        self,
        delivery_repo: DeliveryRepository,
        order_repo: OrderRepository,
        notification_repo: NotificationRepository,
        audit_repo: AuditLogRepository,
    ):
        self.delivery_repo = delivery_repo
        self.order_repo = order_repo
        self.notification_repo = notification_repo
        self.audit_repo = audit_repo

    async def create_delivery(
        self,
        data: DeliveryCreate,
        admin_id: UUID,
    ) -> DeliveryRead:
        order = await self.order_repo.get_by_id_for_update(
            data.order_id
        )

        if order is None:
            raise NotFoundError("Order", str(data.order_id))

        if order.status != OrderStatus.PROCESSING:
            raise ConflictError(
                "Delivery",
                "Only processing orders can be assigned for delivery.",
            )

        existing = await self.delivery_repo.get_by_order_id(
            data.order_id
        )

        if existing is not None:
            raise ConflictError(
                "Delivery",
                "A delivery already exists for this order.",
            )

        delivery = Delivery(
            order_id=order.id,
            status=DeliveryStatus.PENDING,
        )

        created = await self.delivery_repo.create(delivery)

        await self.delivery_repo.create_tracking_event(
            DeliveryTrackingEvent(
                delivery_id=created.id,
                status=created.status,
                description="Delivery created",
            )
        )

        await self.audit_repo.create(
            {
                "admin_id": admin_id,
                "action": "CREATE",
                "resource_type": "DELIVERY",
                "resource_id": str(created.id),
                "description": (
                    f"Admin created delivery for order {order.id}"
                ),
                "new_values": {
                    "order_id": str(order.id),
                    "status": created.status.value,
                },
            }
        )

        return DeliveryRead.model_validate(created)

    async def assign_delivery(
        self,
        delivery_id: UUID,
        data: DeliveryAssign,
        admin_id: UUID,
    ) -> DeliveryRead:
        delivery = await self.delivery_repo.get_by_id_for_update(
            delivery_id
        )

        if delivery is None:
            raise NotFoundError("Delivery", str(delivery_id))

        if delivery.status not in {
            DeliveryStatus.PENDING,
            DeliveryStatus.FAILED,
        }:
            raise ConflictError(
                "Delivery",
                "Only pending or failed deliveries can be assigned.",
            )

        old_values = {
            "courier_name": delivery.courier_name,
            "tracking_number": delivery.tracking_number,
            "status": delivery.status.value,
        }

        delivery.courier_name = data.courier_name
        delivery.tracking_number = data.tracking_number
        delivery.estimated_delivery = data.estimated_delivery

        delivery.status = DeliveryStatus.ASSIGNED
        delivery.failed_reason = None
        delivery.shipped_at = None
        delivery.delivered_at = None

        await self.delivery_repo.save(delivery)

        await self.delivery_repo.create_tracking_event(
            DeliveryTrackingEvent(
                delivery_id=delivery.id,
                status=delivery.status,
                description=(
                    f"Assigned to courier {delivery.courier_name}"
                ),
            )
        )

        await self.audit_repo.create(
            {
                "admin_id": admin_id,
                "action": "STATUS_CHANGE",
                "resource_type": "DELIVERY",
                "resource_id": str(delivery.id),
                "description": (
                    f"Admin assigned courier {data.courier_name} "
                    f"to delivery {delivery.id}"
                ),
                "old_values": old_values,
                "new_values": {
                    "courier_name": delivery.courier_name,
                    "tracking_number": delivery.tracking_number,
                    "status": delivery.status.value,
                },
            }
        )

        return DeliveryRead.model_validate(delivery)

    async def update_status(
        self,
        delivery_id: UUID,
        status: DeliveryStatus,
        failed_reason: str | None = None,
        admin_id: UUID | None = None,
    ) -> DeliveryRead:
        delivery = await self.delivery_repo.get_by_id_for_update(
            delivery_id
        )

        if delivery is None:
            raise NotFoundError("Delivery", str(delivery_id))

        old_status = delivery.status.value
        old_failed_reason = delivery.failed_reason

        allowed_transitions = {
            DeliveryStatus.PENDING: set(),
            DeliveryStatus.ASSIGNED: {
                DeliveryStatus.PICKED_UP,
                DeliveryStatus.FAILED,
            },
            DeliveryStatus.PICKED_UP: {
                DeliveryStatus.IN_TRANSIT,
                DeliveryStatus.FAILED,
            },
            DeliveryStatus.IN_TRANSIT: {
                DeliveryStatus.OUT_FOR_DELIVERY,
                DeliveryStatus.FAILED,
            },
            DeliveryStatus.OUT_FOR_DELIVERY: {
                DeliveryStatus.DELIVERED,
                DeliveryStatus.FAILED,
            },
            DeliveryStatus.DELIVERED: set(),
            DeliveryStatus.FAILED: set(),
        }

        if status not in allowed_transitions[delivery.status]:
            raise ConflictError(
                "Delivery",
                f"Invalid delivery status transition: {delivery.status.value} -> {status.value}",
            )

        if status == DeliveryStatus.FAILED:
            if not failed_reason:
                raise ConflictError(
                    "Delivery",
                    "A failure reason is required.",
                )

            delivery.failed_reason = failed_reason

        order = await self.order_repo.get_by_id_for_update(
            delivery.order_id
        )

        if order is None:
            raise NotFoundError(
                "Order",
                str(delivery.order_id),
            )

        now = datetime.now(timezone.utc)

        if status == DeliveryStatus.PICKED_UP:
            delivery.shipped_at = now
            order.status = OrderStatus.SHIPPED

        if status == DeliveryStatus.DELIVERED:
            if order.status != OrderStatus.SHIPPED:
                raise ConflictError(
                    "Delivery",
                    "Order must be shipped before delivery completion.",
                )

            delivery.delivered_at = now
            order.status = OrderStatus.DELIVERED

        delivery.status = status

        await self.order_repo.save(order)
        await self.delivery_repo.save(delivery)

        await self.delivery_repo.create_tracking_event(
            DeliveryTrackingEvent(
                delivery_id=delivery.id,
                status=delivery.status,
                description=(
                    f"Delivery status changed from {old_status} "
                    f"to {status.value}"
                    + (
                        f". Reason: {failed_reason}"
                        if failed_reason
                        else ""
                    )
                ),
            )
        )

        await self.audit_repo.create(
            {
                "admin_id": admin_id,
                "action": "STATUS_CHANGE",
                "resource_type": "DELIVERY",
                "resource_id": str(delivery.id),
                "description": (
                    f"Admin changed delivery {delivery.id} "
                    f"status from {old_status} to {status.value}"
                ),
                "old_values": {
                    "status": old_status,
                    "failed_reason": old_failed_reason,
                },
                "new_values": {
                    "status": delivery.status.value,
                    "failed_reason": delivery.failed_reason,
                    "order_status": order.status.value,
                },
            }
        )

        notification_details = {
            DeliveryStatus.PICKED_UP: (
                NotificationType.DELIVERY_SHIPPED,
                "Order shipped",
                f"Your order {order.id} has been shipped.",
            ),
            DeliveryStatus.OUT_FOR_DELIVERY: (
                NotificationType.OUT_FOR_DELIVERY,
                "Out for delivery",
                f"Your order {order.id} is out for delivery.",
            ),
            DeliveryStatus.DELIVERED: (
                NotificationType.DELIVERY_DELIVERED,
                "Order delivered",
                f"Your order {order.id} has been delivered.",
            ),
            DeliveryStatus.FAILED: (
                NotificationType.DELIVERY_FAILED,
                "Delivery failed",
                f"Delivery for order {order.id} failed. Reason: {failed_reason}",
            ),
        }

        if status in notification_details:
            notification_type, title, message = notification_details[status]

            await self.notification_repo.create(
                Notification(
                    user_id=order.user_id,
                    notification_type=notification_type,
                    title=title,
                    message=message,
                )
            )

        return DeliveryRead.model_validate(delivery)

    async def get_delivery(
        self,
        delivery_id: UUID,
    ) -> DeliveryRead:
        delivery = await self.delivery_repo.get_by_id(
            delivery_id
        )

        if delivery is None:
            raise NotFoundError("Delivery", str(delivery_id))

        return DeliveryRead.model_validate(delivery)

    async def get_tracking_history(
        self,
        delivery_id: UUID,
        user_id: UUID,
    ) -> list[DeliveryTrackingEventRead]:
        delivery = await self.delivery_repo.get_by_id(
            delivery_id
        )

        if delivery is None:
            raise NotFoundError(
                "Delivery",
                str(delivery_id),
            )

        order = await self.order_repo.get_by_id(
            delivery.order_id
        )

        if order is None:
            raise NotFoundError(
                "Order",
                str(delivery.order_id),
            )

        if order.user_id != user_id:
            raise ForbiddenError(
                "You cannot access this delivery."
            )

        events = await self.delivery_repo.get_tracking_history(
            delivery_id
        )

        return [
            DeliveryTrackingEventRead.model_validate(event)
            for event in events
        ]

    async def get_deliveries(
        self,
        user_id: UUID | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> DeliveryList:
        if user_id is not None:
            deliveries, total = await self.delivery_repo.get_by_user(
                user_id,
                page,
                page_size,
            )
        else:
            deliveries, total = await self.delivery_repo.get_all(
                page,
                page_size,
            )

        return DeliveryList(
            items=[
                DeliveryRead.model_validate(item)
                for item in deliveries
            ],
            total=total,
        )
