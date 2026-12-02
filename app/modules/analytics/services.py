from datetime import date
from app.modules.analytics.repositories import AnalyticsRepository
from app.modules.analytics.schemas import AdminDashboardResponse
from app.modules.orders.repositories import OrderRepository
from app.modules.audit_logs.repositories import AuditLogRepository


class AnalyticsService:
    def __init__(
        self,
        analytics_repo: AnalyticsRepository,
        order_repo: OrderRepository,
        audit_log_repo: AuditLogRepository,
    ) -> None:
        self.analytics_repo = analytics_repo
        self.order_repo = order_repo
        self.audit_log_repo = audit_log_repo

    async def get_dashboard(self) -> AdminDashboardResponse:
        overview = await self.analytics_repo.get_overview()

        user_stats = await self.analytics_repo.get_user_activity_stats()

        order_statuses = (
            await self.analytics_repo.get_order_status_report()
        )

        recent_orders, _ = await self.order_repo.get_all(
            page=1,
            page_size=5,
        )

        recent_activities = await self.audit_log_repo.get_all(
            limit=5,
        )

        top_products = await self.analytics_repo.get_top_products(
            limit=5,
        )

        return AdminDashboardResponse(
            overview=overview,
            active_users=user_stats["active_users"],
            inactive_users=user_stats["inactive_users"],
            order_statuses=order_statuses,
            recent_orders=recent_orders,
            recent_activities=recent_activities,
            top_products=top_products,
        )

    async def get_overview(self):
        return await self.analytics_repo.get_overview()

    async def get_order_status_report(self):
        return await self.analytics_repo.get_order_status_report()

    async def get_top_products(self, limit: int = 10):
        return await self.analytics_repo.get_top_products(limit)

    async def get_top_customers(self, limit: int = 10):
        return await self.analytics_repo.get_top_customers(limit)

    async def get_payment_method_report(self):
        return await self.analytics_repo.get_payment_method_report()

    async def get_coupon_performance(self):
        return await self.analytics_repo.get_coupon_performance()

    async def get_sales_report(
        self,
        start_date: date,
        end_date: date,
        period: str = "daily",
    ):
        if start_date > end_date:
            from app.core.exceptions.errors import ValidationError
            raise ValidationError("start_date cannot be after end_date")

        return await self.analytics_repo.get_sales_report(
            start_date=start_date,
            end_date=end_date,
            period=period,
        )
