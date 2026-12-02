
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from app.core.exceptions.errors import ConflictError, NotFoundError
from app.modules.audit_logs.repositories import AuditLogRepository
from app.modules.coupons.models import Coupon, DiscountType
from app.modules.coupons.repositories import CouponRepository
from app.modules.coupons.schemas import (
    CouponApplyRead,
    CouponCreate,
    CouponList,
    CouponRead,
    CouponUpdate,
)


class CouponService:
    def __init__(
        self,
        coupon_repo: CouponRepository,
        audit_repo: AuditLogRepository,
    ) -> None:
        self.coupon_repo = coupon_repo
        self.audit_repo = audit_repo

    async def create_coupon(
        self,
        data: CouponCreate,
        admin_id: UUID,
    ) -> CouponRead:
        code = data.code.strip().upper()

        existing = await self.coupon_repo.get_by_code(code)

        if existing is not None:
            raise ConflictError("Coupon", code)

        coupon = Coupon(
            code=code,
            description=data.description,
            discount_type=data.discount_type,
            discount_value=data.discount_value,
            min_order_amount=data.min_order_amount,
            max_discount_amount=data.max_discount_amount,
            usage_limit=data.usage_limit,
            starts_at=data.starts_at,
            expires_at=data.expires_at,
        )

        coupon = await self.coupon_repo.create(coupon)

        await self.audit_repo.create(
            {
                "admin_id": admin_id,
                "action": "CREATE",
                "resource_type": "COUPON",
                "resource_id": str(coupon.id),
                "description": f"Admin created coupon {coupon.code}",
                "new_values": {
                    "code": coupon.code,
                    "discount_type": coupon.discount_type.value,
                    "discount_value": str(coupon.discount_value),
                    "min_order_amount": str(coupon.min_order_amount),
                    "max_discount_amount": (
                        str(coupon.max_discount_amount)
                        if coupon.max_discount_amount is not None
                        else None
                    ),
                    "usage_limit": coupon.usage_limit,
                    "is_active": coupon.is_active,
                },
            }
        )

        return CouponRead.model_validate(coupon)

    async def update_coupon(
        self,
        coupon_id: UUID,
        data: CouponUpdate,
        admin_id: UUID,
    ) -> CouponRead:
        coupon = await self.coupon_repo.get_by_id_for_update(
            coupon_id
        )

        if coupon is None:
            raise NotFoundError("Coupon", str(coupon_id))

        updates = data.model_dump(exclude_unset=True)

        old_values = {
            field: (
                getattr(coupon, field).value
                if isinstance(getattr(coupon, field), DiscountType)
                else str(getattr(coupon, field))
                if isinstance(getattr(coupon, field), Decimal)
                else getattr(coupon, field).isoformat()
                if isinstance(getattr(coupon, field), datetime)
                else getattr(coupon, field)
            )
            for field in updates
        }

        discount_type = updates.get(
            "discount_type",
            coupon.discount_type,
        )
        discount_value = updates.get(
            "discount_value",
            coupon.discount_value,
        )

        if (
            discount_type == DiscountType.PERCENTAGE
            and discount_value is not None
            and discount_value > 100
        ):
            raise ValueError(
                "Percentage discount cannot exceed 100."
            )

        starts_at = updates.get("starts_at", coupon.starts_at)
        expires_at = updates.get("expires_at", coupon.expires_at)

        if (
            starts_at is not None
            and expires_at is not None
            and expires_at <= starts_at
        ):
            raise ValueError(
                "Expiry must be after start date."
            )

        usage_limit = updates.get(
            "usage_limit",
            coupon.usage_limit,
        )

        if (
            usage_limit is not None
            and usage_limit < coupon.usage_count
        ):
            raise ValueError(
                "Usage limit cannot be less than current usage count."
            )

        for field, value in updates.items():
            setattr(coupon, field, value)

        coupon = await self.coupon_repo.save(coupon)

        new_values = {
            field: (
                getattr(coupon, field).value
                if isinstance(getattr(coupon, field), DiscountType)
                else str(getattr(coupon, field))
                if isinstance(getattr(coupon, field), Decimal)
                else getattr(coupon, field).isoformat()
                if isinstance(getattr(coupon, field), datetime)
                else getattr(coupon, field)
            )
            for field in updates
        }

        await self.audit_repo.create(
            {
                "admin_id": admin_id,
                "action": "UPDATE",
                "resource_type": "COUPON",
                "resource_id": str(coupon.id),
                "description": f"Admin updated coupon {coupon.code}",
                "old_values": old_values,
                "new_values": new_values,
            }
        )

        return CouponRead.model_validate(coupon)

    async def delete_coupon(
        self,
        coupon_id: UUID,
        admin_id: UUID,
    ) -> None:
        coupon = await self.coupon_repo.get_by_id_for_update(
            coupon_id
        )

        if coupon is None:
            raise NotFoundError("Coupon", str(coupon_id))

        if coupon.usage_count > 0:
            raise ConflictError(
                "Coupon with existing usage",
                str(coupon_id),
            )

        await self.audit_repo.create(
            {
                "admin_id": admin_id,
                "action": "DELETE",
                "resource_type": "COUPON",
                "resource_id": str(coupon.id),
                "description": f"Admin deleted coupon {coupon.code}",
                "old_values": {
                    "code": coupon.code,
                    "discount_type": coupon.discount_type.value,
                    "discount_value": str(coupon.discount_value),
                    "is_active": coupon.is_active,
                },
            }
        )

        await self.coupon_repo.delete(coupon)

    async def get_coupon(
        self,
        coupon_id: UUID,
    ) -> CouponRead:
        coupon = await self.coupon_repo.get_by_id(coupon_id)

        if coupon is None:
            raise NotFoundError("Coupon", str(coupon_id))

        return CouponRead.model_validate(coupon)

    async def get_coupons(
        self,
        page: int,
        page_size: int,
    ) -> CouponList:
        items, total = await self.coupon_repo.get_all(
            page,
            page_size,
        )

        return CouponList(
            items=[
                CouponRead.model_validate(item)
                for item in items
            ],
            total=total,
        )

    async def apply_coupon(
        self,
        user_id: UUID,
        code: str,
        order_amount: Decimal,
    ) -> CouponApplyRead:
        coupon = await self.coupon_repo.get_by_code(
            code.strip().upper()
        )

        if coupon is None:
            raise NotFoundError("Coupon", code)

        now = datetime.now(timezone.utc)

        if not coupon.is_active:
            raise ConflictError("Inactive coupon", coupon.code)

        if now < coupon.starts_at or now >= coupon.expires_at:
            raise ConflictError("Expired or unavailable coupon", coupon.code)

        if (
            coupon.usage_limit is not None
            and coupon.usage_count >= coupon.usage_limit
        ):
            raise ConflictError("Coupon usage limit reached", coupon.code)

        if order_amount < coupon.min_order_amount:
            raise ConflictError(
                "Minimum order amount not reached",
                coupon.code,
            )

        if coupon.discount_type == DiscountType.PERCENTAGE:
            discount = (
                order_amount * coupon.discount_value / Decimal("100")
            )
        else:
            discount = coupon.discount_value

        if coupon.max_discount_amount is not None:
            discount = min(
                discount,
                coupon.max_discount_amount,
            )

        discount = min(discount, order_amount)

        discount = discount.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

        final_amount = order_amount - discount

        return CouponApplyRead(
            coupon_code=coupon.code,
            discount_amount=discount,
            final_amount=final_amount,
        )
