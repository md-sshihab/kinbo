
from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.orders.repositories import OrderRepository
from app.modules.payments.repositories import PaymentRepository
from app.modules.payments.services import PaymentService
from app.modules.users.repositories import UserRepository
from app.modules.notifications.repositories import NotificationRepository


def get_payment_service(session: SessionDep) -> PaymentService:
    return PaymentService(
        payment_repo=PaymentRepository(session),
        order_repo=OrderRepository(session),
        user_repo=UserRepository(session),
        notification_repo=NotificationRepository(session),
    )


PaymentServiceDep = Annotated[
    PaymentService,
    Depends(get_payment_service),
]
