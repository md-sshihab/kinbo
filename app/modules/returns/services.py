
from uuid import UUID

from app.modules.catalog.repositories import ProductRepository
from app.modules.orders.models import OrderStatus
from app.modules.orders.repositories import OrderRepository
from app.modules.returns.models import (
    ReturnItem,
    ReturnRequest,
    ReturnStatus,
)
from app.modules.returns.repositories import ReturnRepository
from app.modules.returns.schemas import (
    ReturnCreate,
    ReturnList,
    ReturnRead,
)
from app.core.exceptions.errors import ConflictError, NotFoundError
from app.modules.audit_logs.repositories import AuditLogRepository

class ReturnService:
    def __init__(
        self,
        return_repo: ReturnRepository,
        order_repo: OrderRepository,
        product_repo: ProductRepository,
        audit_repo: AuditLogRepository,
    ):
        self.return_repo = return_repo
        self.order_repo = order_repo
        self.product_repo = product_repo
        self.audit_repo = audit_repo

    async def create_return(
        self,
        user_id: UUID,
        data: ReturnCreate,
    ) -> ReturnRead:
        order = await self.order_repo.get_by_id_for_update(
            data.order_id
        ) if hasattr(data, "order_id") else None

        if order is None:
            raise NotFoundError("Order", "Order not found")

        if order.user_id != user_id:
            raise NotFoundError("Order", str(order.id))

        if order.status != OrderStatus.DELIVERED:
            raise ConflictError(
                "Return",
                "Only delivered orders can be returned.",
            )

        order_items = {
            item.id: item
            for item in order.items
        }

        requested_ids = [
            item.order_item_id
            for item in data.items
        ]

        if len(requested_ids) != len(set(requested_ids)):
            raise ConflictError(
                "Return",
                "Duplicate order items are not allowed.",
            )

        active_statuses = [
            ReturnStatus.PENDING,
            ReturnStatus.APPROVED,
            ReturnStatus.RECEIVED,
            ReturnStatus.COMPLETED,
        ]

        return_items = []

        for requested_item in data.items:
            order_item = order_items.get(
                requested_item.order_item_id
            )

            if order_item is None:
                raise NotFoundError(
                    "Order item",
                    str(requested_item.order_item_id),
                )

            existing_returns = await self.return_repo.get_by_order_item(
                order_item.id,
                active_statuses,
            )

            already_requested = sum(
                item.quantity
                for item in existing_returns
            )

            if (
                already_requested + requested_item.quantity
                > order_item.quantity
            ):
                raise ConflictError(
                    "Return",
                    f"Requested return quantity exceeds available quantity for {order_item.product_name}.",
                )

            return_items.append(
                ReturnItem(
                    order_item_id=order_item.id,
                    quantity=requested_item.quantity,
                )
            )

        return_request = ReturnRequest(
            order_id=order.id,
            user_id=user_id,
            reason=data.reason,
            status=ReturnStatus.PENDING,
            items=return_items,
        )

        created = await self.return_repo.create(return_request)

        await self.audit_repo.create(
            {
                "admin_id": None,
                "action": "CREATE",
                "resource_type": "RETURN",
                "resource_id": str(created.id),
                "description": (
                    f"Return request created for order {order.id}"
                ),
                "new_values": {
                    "order_id": str(order.id),
                    "user_id": str(user_id),
                    "reason": data.reason,
                    "status": created.status.value,
                    "item_count": len(created.items),
                },
            }
        )

        return ReturnRead.model_validate(created)

    async def update_status(
        self,
        return_id: UUID,
        status: ReturnStatus,
        admin_id: UUID,
        admin_note: str | None = None,
    ) -> ReturnRead:
        return_request = await self.return_repo.get_by_id_for_update(
            return_id
        )

        if return_request is None:
            raise NotFoundError("Return", str(return_id))

        allowed_transitions = {
            ReturnStatus.PENDING: {
                ReturnStatus.APPROVED,
                ReturnStatus.REJECTED,
            },
            ReturnStatus.APPROVED: {
                ReturnStatus.RECEIVED,
            },
            ReturnStatus.RECEIVED: {
                ReturnStatus.COMPLETED,
            },
            ReturnStatus.REJECTED: set(),
            ReturnStatus.COMPLETED: set(),
        }

        if status not in allowed_transitions[return_request.status]:
            raise ConflictError(
                "Return",
                f"Invalid return status transition: {return_request.status.value} -> {status.value}",
            )

        if status == ReturnStatus.COMPLETED:
            for item in return_request.items:
                product = (
                    await self.product_repo.get_by_id_for_stock_for_update(
                        item.order_item.product_id
                    )
                )

                if product is None:
                    raise NotFoundError(
                        "Product",
                        str(item.order_item.product_id),
                    )

                product.stock += item.quantity

        old_status = return_request.status.value

        return_request.status = status

        if admin_note is not None:
            return_request.admin_note = admin_note

        await self.return_repo.save(return_request)



        await self.audit_repo.create(
            {
                "admin_id": admin_id,
                "action": "STATUS_CHANGE",
                "resource_type": "RETURN",
                "resource_id": str(return_request.id),
                "description": (
                    f"Return status changed from "
                    f"{old_status} to {status.value}"
                ),
                "old_values": {
                    "status": old_status,
                },
                "new_values": {
                    "status": status.value,
                    "admin_note": admin_note,
                },
            }
        )

        return ReturnRead.model_validate(return_request)
    async def get_return(
        self,
        return_id: UUID,
        user_id: UUID | None = None,
    ) -> ReturnRead:
        return_request = await self.return_repo.get_by_id(return_id)

        if return_request is None:
            raise NotFoundError("Return", str(return_id))

        if (
            user_id is not None
            and return_request.user_id != user_id
        ):
            raise NotFoundError("Return", str(return_id))

        return ReturnRead.model_validate(return_request)

    async def get_returns(
        self,
        user_id: UUID | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> ReturnList:
        if user_id is not None:
            returns, total = await self.return_repo.get_by_user(
                user_id,
                page,
                page_size,
            )
        else:
            returns, total = await self.return_repo.get_all(
                page,
                page_size,
            )

        return ReturnList(
            items=[
                ReturnRead.model_validate(item)
                for item in returns
            ],
            total=total,
        )
