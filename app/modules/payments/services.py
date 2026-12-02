import hashlib
import hmac
from uuid import UUID
from decimal import Decimal

import httpx

from app.core.config import get_settings
from app.core.exceptions.errors import ConflictError, NotFoundError
from app.modules.orders.models import OrderStatus
from app.modules.orders.repositories import OrderRepository
from app.modules.payments.models import (
    Payment,
    PaymentMethod,
    PaymentStatus,
)
from app.modules.payments.repositories import PaymentRepository
from app.modules.payments.schemas import (
    PaymentCreate,
    PaymentInitiateResponse,
    PaymentRead,
    PaymentStatusUpdate,
)
from app.modules.users.repositories import UserRepository
from app.modules.notifications.repositories import NotificationRepository
from app.modules.notifications.models import Notification, NotificationType


class PaymentService:
    def __init__(
        self,
        payment_repo: PaymentRepository,
        order_repo: OrderRepository,
        user_repo: UserRepository,
        notification_repo: NotificationRepository,
    ) -> None:
        self.payment_repo = payment_repo
        self.order_repo = order_repo
        self.user_repo = user_repo
        self.notification_repo = notification_repo

    async def create_payment(
        self,
        user_id: UUID,
        order_id: UUID,
        data: PaymentCreate,
    ) -> PaymentRead:
        order = await self.order_repo.get_by_id_for_user(
            order_id,
            user_id,
        )

        if order is None:
            raise NotFoundError("Order", str(order_id))

        if order.status == OrderStatus.CANCELLED:
            raise ConflictError(
                "Payment",
                "Cannot create payment for a cancelled order",
            )

        existing_payment = await self.payment_repo.get_by_order_id(
            order_id
        )

        if existing_payment is not None:
            raise ConflictError(
                "Payment",
                "Payment already exists for this order",
            )

        payment = Payment(
            order_id=order.id,
            method=data.method,
            status=PaymentStatus.PENDING,
            amount=order.total_amount,
        )

        payment = await self.payment_repo.create(payment)

        return PaymentRead.model_validate(payment)

    async def initiate_online_payment(
        self,
        payment_id: UUID,
        user_id: UUID,
    ) -> PaymentInitiateResponse:
        settings = get_settings()

        payment = await self.payment_repo.get_by_id_for_update(
            payment_id
        )

        if payment is None:
            raise NotFoundError("Payment", str(payment_id))

        if payment.method != PaymentMethod.ONLINE:
            raise ConflictError(
                "Payment",
                "Only online payments can be initiated",
            )

        if payment.status != PaymentStatus.PENDING:
            raise ConflictError(
                "Payment",
                "Only pending payments can be initiated",
            )

        order = await self.order_repo.get_by_id_for_user(
            payment.order_id,
            user_id,
        )

        if order is None:
            raise NotFoundError("Order", str(payment.order_id))

        user = await self.user_repo.get_by_id(user_id)

        if user is None:
            raise NotFoundError("User", str(user_id))

        if not settings.SSLCOMMERZ_STORE_ID:
            raise ConflictError(
                "SSLCommerz",
                "Store ID is not configured",
            )

        if not settings.SSLCOMMERZ_STORE_PASSWORD.get_secret_value():
            raise ConflictError(
                "SSLCommerz",
                "Store password is not configured",
            )

        if payment.amount < 10 or payment.amount > 500000:
            raise ConflictError(
                "Payment",
                "SSLCommerz supports transactions from 10 to 500000 BDT",
            )

        backend_url = settings.BACKEND_PUBLIC_URL.rstrip("/")
        tran_id = payment.id.hex[:30]

        product_names = ", ".join(
            item.product_name for item in order.items
        )

        payload = {
            "store_id": settings.SSLCOMMERZ_STORE_ID,
            "store_passwd": (
                settings.SSLCOMMERZ_STORE_PASSWORD.get_secret_value()
            ),
            "total_amount": str(payment.amount),
            "currency": "BDT",
            "tran_id": tran_id,
            "value_a": str(payment.id),
            "success_url": (
                f"{backend_url}/api/v1/payments/sslcommerz/success"
            ),
            "fail_url": (
                f"{backend_url}/api/v1/payments/sslcommerz/fail"
            ),
            "cancel_url": (
                f"{backend_url}/api/v1/payments/sslcommerz/cancel"
            ),
            "ipn_url": (
                f"{backend_url}/api/v1/payments/sslcommerz/ipn"
            ),
            "cus_name": user.full_name,
            "cus_email": user.email,
            "cus_add1": order.shipping_address[:50],
            "cus_phone": user.phone,
            "cus_country": "Bangladesh",
            "ship_name": user.full_name,
            "ship_add1": order.shipping_address[:50],
            "ship_country": "Bangladesh",
            "shipping_method": "NO",
            "product_name": product_names[:255] or "E-commerce order",
            "product_category": "E-commerce",
            "product_profile": "general",
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{settings.SSLCOMMERZ_BASE_URL}/gwprocess/v4/api.php",
                    data=payload,
                )
                response.raise_for_status()
                result = response.json()

        except (httpx.HTTPError, ValueError):
            raise ConflictError(
                "SSLCommerz",
                "Unable to communicate with payment gateway",
            )

        gateway_url = result.get("GatewayPageURL")

        if (
            result.get("status") != "SUCCESS"
            or not gateway_url
            or not gateway_url.startswith(
                f"{settings.SSLCOMMERZ_BASE_URL}/"
            )
        ):
            raise ConflictError(
                "SSLCommerz",
                result.get(
                    "failedreason",
                    "Payment session creation failed",
                ),
            )

        payment.provider = "sslcommerz"
        await self.payment_repo.save(payment)




        return PaymentInitiateResponse(
            payment_id=payment.id,
            gateway_url=gateway_url,
            status=payment.status,
        )


    def verify_sslcommerz_ipn_signature(
        self,
        payload: dict[str, str],
    ) -> bool:
        settings = get_settings()

        verify_sign = payload.get("verify_sign")
        verify_key = payload.get("verify_key")

        if not verify_sign or not verify_key:
            return False

        keys = verify_key.split(",")

        if (
            not keys
            or len(keys) != len(set(keys))
            or any(not key or key not in payload for key in keys)
        ):
            return False

        data = {
            key: payload[key]
            for key in keys
        }

        store_password = (
            settings.SSLCOMMERZ_STORE_PASSWORD.get_secret_value()
        )

        data["store_passwd"] = hashlib.md5(
            store_password.encode("utf-8")
        ).hexdigest()

        hash_string = "&".join(
            f"{key}={data[key]}"
            for key in sorted(data)
        )

        expected_sign = hashlib.md5(
            hash_string.encode("utf-8")
        ).hexdigest()

        return hmac.compare_digest(
            expected_sign,
            verify_sign,
        )


    async def validate_sslcommerz_payment(
        self,
        val_id: str,
    ) -> PaymentRead:
        settings = get_settings()

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    f"{settings.SSLCOMMERZ_BASE_URL}/validator/api/validationserverAPI.php",
                    params={
                        "val_id": val_id,
                        "store_id": settings.SSLCOMMERZ_STORE_ID,
                        "store_passwd": (
                            settings.SSLCOMMERZ_STORE_PASSWORD.get_secret_value()
                        ),
                        "format": "json",
                    },
                )
                response.raise_for_status()
                result = response.json()

        except (httpx.HTTPError, ValueError):
            raise ConflictError(
                "SSLCommerz",
                "Payment validation request failed",
            )

        if result.get("status") not in {"VALID", "VALIDATED"}:
            raise ConflictError(
                "SSLCommerz",
                "Transaction is not valid",
            )
        if result.get("APIConnect") != "DONE":
            raise ConflictError(
                "SSLCommerz",
                "Payment gateway authentication failed",
            )
        if str(result.get("risk_level", "0")) == "1":
            raise ConflictError(
                "SSLCommerz",
                "Risky transaction requires manual verification",
            )

        if result.get("val_id") != val_id:
            raise ConflictError(
                "SSLCommerz",
                "Validation ID mismatch",
            )
        payment_reference = result.get("value_a")

        try:
            payment_id = UUID(payment_reference)
        except (ValueError, TypeError):
            raise ConflictError(
                "SSLCommerz",
                "Invalid payment reference",
            )

        payment = await self.payment_repo.get_by_id_for_update(
            payment_id
        )

        if payment is None:
            raise NotFoundError("Payment", str(payment_id))

        if payment.method != PaymentMethod.ONLINE:
            raise ConflictError(
                "SSLCommerz",
                "Payment method mismatch",
            )

        if result.get("tran_id") != payment.id.hex[:30]:
            raise ConflictError(
                "SSLCommerz",
                "Transaction ID mismatch",
            )

        if result.get("currency") != "BDT":
            raise ConflictError(
                "SSLCommerz",
                "Payment currency mismatch",
            )

        try:
            gateway_amount = Decimal(str(result.get("amount")))
        except (ValueError, TypeError, ArithmeticError):
            raise ConflictError(
                "SSLCommerz",
                "Invalid transaction amount",
            )

        if not gateway_amount.is_finite() or gateway_amount <= 0:
            raise ConflictError(
                "SSLCommerz",
                "Invalid transaction amount",
            )

        if gateway_amount != payment.amount:
            raise ConflictError(
                "SSLCommerz",
                "Payment amount mismatch",
            )

        bank_transaction_id = result.get("bank_tran_id")

        if not bank_transaction_id:
            raise ConflictError(
                "SSLCommerz",
                "Bank transaction ID is missing",
            )

        if payment.status == PaymentStatus.PAID:
            if payment.transaction_id == bank_transaction_id:
                return PaymentRead.model_validate(payment)

            raise ConflictError(
                "SSLCommerz",
                "Payment was already completed with another transaction",
            )

        if payment.status != PaymentStatus.PENDING:
            raise ConflictError(
                "SSLCommerz",
                "Payment is not pending",
            )

        order = await self.order_repo.get_by_id_for_update(
            payment.order_id
        )

        if order is None:
            raise NotFoundError("Order", str(payment.order_id))

        if order.status != OrderStatus.PENDING:
            raise ConflictError(
                "Order",
                "Order must be pending to confirm a successful payment",
            )

        payment.status = PaymentStatus.PAID
        payment.transaction_id = bank_transaction_id
        payment.provider = "sslcommerz"

        order.status = OrderStatus.CONFIRMED

        await self.order_repo.save(order)
        await self.payment_repo.save(payment)

        await self.notification_repo.create(
            Notification(
                user_id=order.user_id,
                notification_type=NotificationType.PAYMENT_SUCCESSFUL,
                title="Payment successful",
                message=f"Payment for order {order.id} was successful.",
            )
        )

        if payment.method == PaymentMethod.ONLINE:
            await self.notification_repo.create(
                Notification(
                    user_id=order.user_id,
                    notification_type=NotificationType.ORDER_CONFIRMED,
                    title="Order confirmed",
                    message=f"Your order {order.id} has been confirmed.",
                )
            )

        return PaymentRead.model_validate(payment)



    async def get_payment(
        self,
        order_id: UUID,
        user_id: UUID,
        is_admin: bool = False,
    ) -> PaymentRead:
        if is_admin:
            order = await self.order_repo.get_by_id(order_id)
        else:
            order = await self.order_repo.get_by_id_for_user(
                order_id,
                user_id,
            )

        if order is None:
            raise NotFoundError("Order", str(order_id))


        payment = await self.payment_repo.get_by_order_id(order_id)

        if payment is None:
            raise NotFoundError("Payment", str(order_id))

        return PaymentRead.model_validate(payment)

    async def get_all_payments(
        self,
        page: int = 1,
        page_size: int = 10,
    ) -> tuple[list[PaymentRead], int]:
        payments, total = await self.payment_repo.get_all(
            page,
            page_size,
        )

        return (
            [
                PaymentRead.model_validate(payment)
                for payment in payments
            ],
            total,
        )


    async def update_status(
        self,
        payment_id: UUID,
        data: PaymentStatusUpdate,
    ) -> PaymentRead:
        payment = await self.payment_repo.get_by_id_for_update(
            payment_id
        )

        if payment is None:
            raise NotFoundError("Payment", str(payment_id))

        allowed_transitions = {
            PaymentStatus.PENDING: {
                PaymentStatus.PAID,
                PaymentStatus.FAILED,
            },
            PaymentStatus.PAID: set(),
            PaymentStatus.FAILED: set(),
            PaymentStatus.REFUNDED: set(),
        }

        if data.status not in allowed_transitions[payment.status]:
            raise ConflictError(
                "Invalid payment status transition",
                f"{payment.status.value} -> {data.status.value}",
            )

        if data.status == PaymentStatus.PAID:

            if payment.method == PaymentMethod.ONLINE:
                raise ConflictError(
                    "Payment",
                    "Online payments must be verified through the payment gateway.",
                )

            if payment.method == PaymentMethod.COD:
                order = await self.order_repo.get_by_id(
                    payment.order_id
                )

                if order is None:
                    raise NotFoundError(
                        "Order",
                        str(payment.order_id),
                    )

                if order.status != OrderStatus.DELIVERED:
                    raise ConflictError(
                        "Payment",
                        "COD payment can only be marked as paid after order delivery",
                    )

            elif payment.method == PaymentMethod.ONLINE:
                if not data.transaction_id:
                    raise ConflictError(
                        "Payment",
                        "Transaction ID is required for online payment",
                    )

                if not data.provider:
                    raise ConflictError(
                        "Payment",
                        "Provider is required for online payment",
                    )

                order = await self.order_repo.get_by_id_for_update(
                    payment.order_id
                )

                if order is None:
                    raise NotFoundError(
                        "Order",
                        str(payment.order_id),
                    )

                if order.status != OrderStatus.PENDING:
                    raise ConflictError(
                        "Order",
                        "Order must be pending to confirm a successful payment",
                    )

                order.status = OrderStatus.CONFIRMED
                await self.order_repo.save(order)

            payment.transaction_id = data.transaction_id
            payment.provider = data.provider

        payment.status = data.status

        await self.payment_repo.save(payment)

        return PaymentRead.model_validate(payment)
