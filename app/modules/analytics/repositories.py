from datetime import UTC, date, datetime, time
from decimal import Decimal

from sqlalchemy import Date, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.analytics.schemas import AnalyticsOverview
from app.modules.catalog.models import Product
from app.modules.orders.models import Order, OrderItem, OrderStatus
from app.modules.payments.models import Payment, PaymentStatus
from app.modules.refunds.models import Refund, RefundStatus
from app.modules.users.models import Role, User


class AnalyticsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_user_activity_stats(self) -> dict[str, int]:
        result = await self.session.execute(
            select(
                func.count(User.id)
                .filter(User.is_active.is_(True))
                .label("active_users"),
                func.count(User.id)
                .filter(User.is_active.is_(False))
                .label("inactive_users"),
            )
        )

        row = result.one()

        return {
            "active_users": row.active_users,
            "inactive_users": row.inactive_users,
        }

    async def get_overview(self) -> AnalyticsOverview:
        total_orders = select(func.count(Order.id)).scalar_subquery()

        total_revenue = (
            select(func.coalesce(func.sum(Payment.amount), 0))
            .where(
                Payment.status.in_(
                    [
                        PaymentStatus.PAID,
                        PaymentStatus.REFUNDED,
                    ]
                )
            )
            .scalar_subquery()
        )

        total_refunds = (
            select(func.coalesce(func.sum(Refund.amount), 0))
            .where(Refund.status == RefundStatus.COMPLETED)
            .scalar_subquery()
        )

        total_customers = (
            select(func.count(User.id))
            .where(User.role == Role.CUSTOMER)
            .scalar_subquery()
        )

        total_products = select(func.count(Product.id)).scalar_subquery()

        result = await self.session.execute(
            select(
                total_orders.label("total_orders"),
                total_revenue.label("total_revenue"),
                total_refunds.label("total_refunds"),
                total_customers.label("total_customers"),
                total_products.label("total_products"),
            )
        )

        row = result.one()

        revenue = Decimal(str(row.total_revenue or 0))
        refunds = Decimal(str(row.total_refunds or 0))

        return AnalyticsOverview(
            total_orders=row.total_orders or 0,
            total_revenue=revenue,
            total_refunds=refunds,
            net_revenue=revenue - refunds,
            total_customers=row.total_customers or 0,
            total_products=row.total_products or 0,
        )

    async def get_order_status_report(self) -> list[dict]:
        result = await self.session.execute(
            select(
                Order.status,
                func.count(Order.id).label("count"),
            )
            .group_by(Order.status)
            .order_by(Order.status)
        )

        return [
            {
                "status": row.status.value,
                "count": row.count,
            }
            for row in result
        ]

    async def get_top_products(
        self,
        limit: int = 10,
    ) -> list[dict]:
        result = await self.session.execute(
            select(
                OrderItem.product_id,
                OrderItem.product_name,
                func.sum(OrderItem.quantity).label("total_quantity"),
                func.sum(OrderItem.quantity * OrderItem.unit_price).label(
                    "total_revenue"
                ),
            )
            .join(Order, Order.id == OrderItem.order_id)
            .where(Order.status != OrderStatus.CANCELLED)
            .group_by(
                OrderItem.product_id,
                OrderItem.product_name,
            )
            .order_by(func.sum(OrderItem.quantity).desc())
            .limit(limit)
        )

        return [
            {
                "product_id": str(row.product_id),
                "product_name": row.product_name,
                "total_quantity": row.total_quantity,
                "total_revenue": row.total_revenue or Decimal("0.00"),
            }
            for row in result
        ]

    async def get_top_customers(
        self,
        limit: int = 10,
    ) -> list[dict]:
        result = await self.session.execute(
            select(
                User.id.label("user_id"),
                User.full_name,
                func.count(Order.id).label("total_orders"),
                func.sum(Order.total_amount).label("total_spent"),
            )
            .join(Order, Order.user_id == User.id)
            .where(Order.status != OrderStatus.CANCELLED)
            .group_by(User.id, User.full_name)
            .order_by(func.sum(Order.total_amount).desc())
            .limit(limit)
        )

        return [
            {
                "user_id": str(row.user_id),
                "full_name": row.full_name,
                "total_orders": row.total_orders,
                "total_spent": row.total_spent or Decimal("0.00"),
            }
            for row in result
        ]

    async def get_payment_method_report(self) -> list[dict]:
        result = await self.session.execute(
            select(
                Payment.method,
                func.count(Payment.id).label("total_payments"),
                func.sum(Payment.amount).label("total_amount"),
            )
            .where(
                Payment.status.in_(
                    [
                        PaymentStatus.PAID,
                        PaymentStatus.REFUNDED,
                    ]
                )
            )
            .group_by(Payment.method)
            .order_by(Payment.method)
        )

        return [
            {
                "method": row.method.value,
                "total_payments": row.total_payments,
                "total_amount": row.total_amount or Decimal("0.00"),
            }
            for row in result
        ]

    async def get_coupon_performance(self) -> list[dict]:
        result = await self.session.execute(
            select(
                Order.coupon_code,
                func.count(Order.id).label("total_orders"),
                func.sum(Order.discount_amount).label("total_discount"),
                func.sum(Order.total_amount).label("total_revenue"),
            )
            .where(
                Order.coupon_code.is_not(None),
                Order.status != OrderStatus.CANCELLED,
            )
            .group_by(Order.coupon_code)
            .order_by(func.count(Order.id).desc())
        )

        return [
            {
                "coupon_code": row.coupon_code,
                "total_orders": row.total_orders,
                "total_discount": row.total_discount or Decimal("0.00"),
                "total_revenue": row.total_revenue or Decimal("0.00"),
            }
            for row in result
        ]

    async def get_sales_report(
        self,
        start_date: date,
        end_date: date,
        period: str = "daily",
    ) -> dict:
        granularity = {
            "daily": "day",
            "weekly": "week",
            "monthly": "month",
        }[period]

        start_datetime = datetime.combine(
            start_date,
            time.min,
            tzinfo=UTC,
        )

        end_datetime = datetime.combine(
            end_date,
            time.min,
            tzinfo=UTC,
        )

        from datetime import timedelta

        end_datetime += timedelta(days=1)

        report_data = {}

        order_period = func.date_trunc(
            granularity,
            Order.created_at,
        ).cast(Date)

        order_result = await self.session.execute(
            select(
                order_period.label("period"),
                func.count(Order.id).label("total_orders"),
            )
            .where(
                Order.created_at >= start_datetime,
                Order.created_at < end_datetime,
            )
            .group_by(order_period)
        )

        for row in order_result:
            report_data[row.period] = {
                "date": row.period,
                "total_orders": row.total_orders,
                "total_revenue": Decimal("0.00"),
                "total_refunds": Decimal("0.00"),
            }

        payment_period = func.date_trunc(
            granularity,
            Payment.created_at,
        ).cast(Date)

        payment_result = await self.session.execute(
            select(
                payment_period.label("period"),
                func.sum(Payment.amount).label("revenue"),
            )
            .where(
                Payment.created_at >= start_datetime,
                Payment.created_at < end_datetime,
                Payment.status.in_(
                    [
                        PaymentStatus.PAID,
                        PaymentStatus.REFUNDED,
                    ]
                ),
            )
            .group_by(payment_period)
        )

        for row in payment_result:
            report_data.setdefault(
                row.period,
                {
                    "date": row.period,
                    "total_orders": 0,
                    "total_revenue": Decimal("0.00"),
                    "total_refunds": Decimal("0.00"),
                },
            )
            report_data[row.period]["total_revenue"] = row.revenue or Decimal("0.00")

        refund_period = func.date_trunc(
            granularity,
            Refund.created_at,
        ).cast(Date)

        refund_result = await self.session.execute(
            select(
                refund_period.label("period"),
                func.sum(Refund.amount).label("refunds"),
            )
            .where(
                Refund.created_at >= start_datetime,
                Refund.created_at < end_datetime,
                Refund.status == RefundStatus.COMPLETED,
            )
            .group_by(refund_period)
        )

        for row in refund_result:
            report_data.setdefault(
                row.period,
                {
                    "date": row.period,
                    "total_orders": 0,
                    "total_revenue": Decimal("0.00"),
                    "total_refunds": Decimal("0.00"),
                },
            )
            report_data[row.period]["total_refunds"] = row.refunds or Decimal("0.00")

        items = []

        for item in sorted(report_data.values(), key=lambda x: x["date"]):
            item["net_revenue"] = item["total_revenue"] - item["total_refunds"]
            items.append(item)

        total_revenue = sum(
            (item["total_revenue"] for item in items),
            Decimal("0.00"),
        )

        total_refunds = sum(
            (item["total_refunds"] for item in items),
            Decimal("0.00"),
        )

        return {
            "items": items,
            "total_revenue": total_revenue,
            "total_refunds": total_refunds,
            "net_revenue": total_revenue - total_refunds,
        }
