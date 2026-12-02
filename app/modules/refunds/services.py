
from decimal import Decimal
from uuid import UUID

import httpx

from app.core.config import get_settings
from app.core.exceptions.errors import ConflictError, NotFoundError
from app.modules.payments.models import (
    PaymentMethod,
    PaymentStatus,
)
from app.modules.payments.repositories import PaymentRepository
from app.modules.refunds.models import Refund, RefundStatus
from app.modules.refunds.repositories import RefundRepository
from app.modules.refunds.schemas import (
    RefundCreate,
    RefundRead,
)
from app.modules.audit_logs.repositories import AuditLogRepository


class RefundService:
    def __init__(
        self,
        refund_repo: RefundRepository,
        payment_repo: PaymentRepository,
        audit_repo: AuditLogRepository,
    ):
        self.refund_repo = refund_repo
        self.payment_repo = payment_repo
        self.audit_repo = audit_repo

    def _get_gateway_credentials(self):
        settings = get_settings()

        store_id = settings.SSLCOMMERZ_STORE_ID
        store_password = (
            settings.SSLCOMMERZ_STORE_PASSWORD.get_secret_value()
        )

        if not store_id or not store_password:
            raise ConflictError(
                "SSLCommerz",
                "Store credentials are not configured",
            )

        return settings, store_id, store_password

    async def create_refund(
        self,
        payment_id: UUID,
        data: RefundCreate,
        admin_id: UUID,
    ) -> RefundRead:
        payment = await self.payment_repo.get_by_id_for_update(
            payment_id
        )

        if payment is None:
            raise NotFoundError("Payment", str(payment_id))

        if payment.method != PaymentMethod.ONLINE:
            raise ConflictError(
                "Refund",
                "Only online payments can be refunded",
            )

        if payment.status != PaymentStatus.PAID:
            raise ConflictError(
                "Refund",
                "Only paid payments can be refunded",
            )

        if (
            payment.provider != "sslcommerz"
            or not payment.transaction_id
        ):
            raise ConflictError(
                "Refund",
                "Valid SSLCommerz transaction is required",
            )

        total_refunded = await self.refund_repo.get_total_refunded(
            payment_id
        )

        remaining_amount = payment.amount - Decimal(
            str(total_refunded or 0)
        )

        if data.amount > remaining_amount:
            raise ConflictError(
                "Refund",
                f"Maximum refundable amount is {remaining_amount}",
            )

        refund = Refund(
            payment_id=payment_id,
            amount=data.amount,
            reason=data.reason,
            status=RefundStatus.PENDING,
        )

        refund = await self.refund_repo.create(refund)

        await self.audit_repo.create(
            {
                "admin_id": admin_id,
                "action": "CREATE",
                "resource_type": "REFUND",
                "resource_id": str(refund.id),
                "description": (
                    f"Refund created for payment {payment_id}"
                ),
                "new_values": {
                    "payment_id": str(payment_id),
                    "amount": str(refund.amount),
                    "reason": refund.reason,
                    "status": refund.status.value,
                },
            }
        )

        return RefundRead.model_validate(refund)

    async def initiate_refund(
        self,
        refund_id: UUID,
        admin_id: UUID,
    ) -> RefundRead:
        refund = await self.refund_repo.get_by_id_for_update(
            refund_id
        )

        if refund is None:
            raise NotFoundError("Refund", str(refund_id))

        if refund.status == RefundStatus.PROCESSING:
            if refund.provider_refund_id:
                return RefundRead.model_validate(refund)

        if refund.status != RefundStatus.PENDING:
            raise ConflictError(
                "Refund",
                "Only pending refunds can be initiated",
            )

        payment = await self.payment_repo.get_by_id_for_update(
            refund.payment_id
        )

        if payment is None:
            raise NotFoundError(
                "Payment",
                str(refund.payment_id),
            )

        if payment.status != PaymentStatus.PAID:
            raise ConflictError(
                "Payment",
                "Payment must be paid before refund initiation",
            )

        if not payment.transaction_id:
            raise ConflictError(
                "Payment",
                "Bank transaction ID is missing",
            )

        settings, store_id, store_password = (
            self._get_gateway_credentials()
        )

        refund_trans_id = refund.id.hex[:30]

        payload = {
            "bank_tran_id": payment.transaction_id,
            "refund_trans_id": refund_trans_id,
            "refund_amount": str(refund.amount),
            "refund_remarks": (
                refund.reason or "Customer refund"
            )[:255],
            "refe_id": str(refund.id),
            "store_id": store_id,
            "store_passwd": store_password,
            "format": "json",
        }

        endpoint = (
            f"{settings.SSLCOMMERZ_BASE_URL}"
            "/validator/api/merchantTransIDvalidationAPI.php"
        )

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    endpoint,
                    params=payload,
                )
                response.raise_for_status()
                result = response.json()

        except (httpx.HTTPError, ValueError) as exc:
            raise ConflictError(
                "SSLCommerz",
                "Unable to initiate refund with gateway",
            ) from exc

        if result.get("APIConnect") != "DONE":
            raise ConflictError(
                "SSLCommerz",
                "Gateway authentication or connection failed",
            )

        if result.get("bank_tran_id") != payment.transaction_id:
            raise ConflictError(
                "SSLCommerz",
                "Gateway bank transaction ID mismatch",
            )

        gateway_status = result.get("status")
        refund_ref_id = result.get("refund_ref_id")

        if gateway_status == "failed":
            refund.status = RefundStatus.FAILED
            await self.refund_repo.save(refund)

            await self.audit_repo.create(
                {
                    "admin_id": admin_id,
                    "action": "STATUS_CHANGE",
                    "resource_type": "REFUND",
                    "resource_id": str(refund.id),
                    "description": "Refund initiation failed",
                    "old_values": {"status": "pending"},
                    "new_values": {"status": "failed"},
                }
            )

            return RefundRead.model_validate(refund)

        if gateway_status not in {"success", "processing"}:
            raise ConflictError(
                "SSLCommerz",
                "Unexpected refund initiation response",
            )

        if not refund_ref_id:
            raise ConflictError(
                "SSLCommerz",
                "Gateway refund reference ID is missing",
            )

        refund.provider_refund_id = refund_ref_id
        refund.status = RefundStatus.PROCESSING

        await self.refund_repo.save(refund)

        await self.audit_repo.create(
            {
                "admin_id": admin_id,
                "action": "STATUS_CHANGE",
                "resource_type": "REFUND",
                "resource_id": str(refund.id),
                "description": "Refund sent to SSLCommerz",
                "old_values": {"status": "pending"},
                "new_values": {
                    "status": "processing",
                    "provider_refund_id": refund_ref_id,
                },
            }
        )

        return RefundRead.model_validate(refund)

    async def verify_refund(
        self,
        refund_id: UUID,
        admin_id: UUID,
    ) -> RefundRead:
        refund = await self.refund_repo.get_by_id_for_update(
            refund_id
        )

        if refund is None:
            raise NotFoundError("Refund", str(refund_id))

        if refund.status != RefundStatus.PROCESSING:
            raise ConflictError(
                "Refund",
                "Only processing refunds can be verified",
            )

        if not refund.provider_refund_id:
            raise ConflictError(
                "Refund",
                "Gateway refund reference ID is missing",
            )

        payment = await self.payment_repo.get_by_id_for_update(
            refund.payment_id
        )

        if payment is None:
            raise NotFoundError(
                "Payment",
                str(refund.payment_id),
            )

        settings, store_id, store_password = (
            self._get_gateway_credentials()
        )

        payload = {
            "refund_ref_id": refund.provider_refund_id,
            "store_id": store_id,
            "store_passwd": store_password,
            "format": "json",
        }

        endpoint = (
            f"{settings.SSLCOMMERZ_BASE_URL}"
            "/validator/api/merchantTransIDvalidationAPI.php"
        )

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    endpoint,
                    params=payload,
                )
                response.raise_for_status()
                result = response.json()

        except (httpx.HTTPError, ValueError) as exc:
            raise ConflictError(
                "SSLCommerz",
                "Unable to verify refund status",
            ) from exc

        if result.get("APIConnect") != "DONE":
            raise ConflictError(
                "SSLCommerz",
                "Refund verification failed",
            )

        if result.get("refund_ref_id") != refund.provider_refund_id:
            raise ConflictError(
                "SSLCommerz",
                "Refund reference ID mismatch",
            )

        if result.get("bank_tran_id") != payment.transaction_id:
            raise ConflictError(
                "SSLCommerz",
                "Bank transaction ID mismatch",
            )

        if result.get("tran_id") != payment.id.hex[:30]:
            raise ConflictError(
                "SSLCommerz",
                "Original transaction ID mismatch",
            )

        gateway_status = result.get("status")

        if gateway_status == "processing":
            return RefundRead.model_validate(refund)

        if gateway_status != "refunded":
            raise ConflictError(
                "SSLCommerz",
                f"Refund is not confirmed. Gateway status: {gateway_status}",
            )

        refund.status = RefundStatus.COMPLETED

        await self.refund_repo.save(refund)

        await self.audit_repo.create(
            {
                "admin_id": admin_id,
                "action": "STATUS_CHANGE",
                "resource_type": "REFUND",
                "resource_id": str(refund.id),
                "description": "Refund completed successfully",
                "old_values": {"status": "processing"},
                "new_values": {"status": "completed"},
            }
        )

        total_refunded = await self.refund_repo.get_total_completed(
            refund.payment_id
        )

        if Decimal(str(total_refunded or 0)) >= payment.amount:
            payment.status = PaymentStatus.REFUNDED
            await self.payment_repo.save(payment)

            await self.audit_repo.create(
                {
                    "admin_id": admin_id,
                    "action": "STATUS_CHANGE",
                    "resource_type": "PAYMENT",
                    "resource_id": str(payment.id),
                    "description": "Payment fully refunded",
                    "old_values": {"status": "paid"},
                    "new_values": {"status": "refunded"},
                }
            )

        return RefundRead.model_validate(refund)

    async def get_refund(
        self,
        refund_id: UUID,
    ) -> RefundRead:
        refund = await self.refund_repo.get_by_id(refund_id)

        if refund is None:
            raise NotFoundError("Refund", str(refund_id))

        return RefundRead.model_validate(refund)

    async def get_payment_refunds(
        self,
        payment_id: UUID,
    ) -> list[RefundRead]:
        payment = await self.payment_repo.get_by_id(payment_id)

        if payment is None:
            raise NotFoundError("Payment", str(payment_id))

        refunds = await self.refund_repo.get_by_payment_id(
            payment_id
        )

        return [
            RefundRead.model_validate(refund)
            for refund in refunds
        ]

    async def get_all_refunds(
        self,
        page: int = 1,
        page_size: int = 10,
    ) -> tuple[list[RefundRead], int]:
        refunds, total = await self.refund_repo.get_all(
            page,
            page_size,
        )

        return (
            [
                RefundRead.model_validate(refund)
                for refund in refunds
            ],
            total,
        )
