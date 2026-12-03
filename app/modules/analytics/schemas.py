from datetime import date
from decimal import Decimal

from pydantic import BaseModel

from app.modules.audit_logs.schemas import AuditLogRead
from app.modules.orders.schemas import OrderRead


class AnalyticsOverview(BaseModel):
    total_orders: int
    total_revenue: Decimal
    total_refunds: Decimal
    net_revenue: Decimal
    total_customers: int
    total_products: int


class SalesReportItem(BaseModel):
    date: date
    total_orders: int
    total_revenue: Decimal
    total_refunds: Decimal
    net_revenue: Decimal


class SalesReport(BaseModel):
    items: list[SalesReportItem]
    total_revenue: Decimal
    total_refunds: Decimal
    net_revenue: Decimal


class OrderStatusReport(BaseModel):
    status: str
    count: int


class TopProductReport(BaseModel):
    product_id: str
    product_name: str
    total_quantity: int
    total_revenue: Decimal


class TopCustomerReport(BaseModel):
    user_id: str
    total_orders: int
    total_spent: Decimal


class PaymentMethodReport(BaseModel):
    method: str
    total_payments: int
    total_amount: Decimal


class CouponPerformanceReport(BaseModel):
    coupon_code: str
    total_orders: int
    total_discount: Decimal
    total_revenue: Decimal


class AdminDashboardResponse(BaseModel):
    overview: AnalyticsOverview
    active_users: int
    inactive_users: int
    order_statuses: list[OrderStatusReport]
    recent_orders: list[OrderRead]
    recent_activities: list[AuditLogRead]
    top_products: list[TopProductReport]
