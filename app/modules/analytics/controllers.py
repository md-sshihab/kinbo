from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Response, status

from app.modules.analytics.dependencies import AnalyticsServiceDep
from app.modules.analytics.exports import build_export_file
from app.modules.analytics.schemas import (
    AdminDashboardResponse,
    AnalyticsOverview,
    SalesReport,
)
from app.modules.users.dependencies import require_admin

router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"],
    dependencies=[Depends(require_admin)],
)


@router.get(
    "/dashboard",
    response_model=AdminDashboardResponse,
    status_code=status.HTTP_200_OK,
)
async def get_dashboard(
    service: AnalyticsServiceDep,
) -> AdminDashboardResponse:
    return await service.get_dashboard()


@router.get(
    "/overview",
    response_model=AnalyticsOverview,
    status_code=status.HTTP_200_OK,
)
async def get_overview(
    service: AnalyticsServiceDep,
) -> AnalyticsOverview:
    return await service.get_overview()


@router.get(
    "/orders/status",
    status_code=status.HTTP_200_OK,
)
async def get_order_status_report(
    service: AnalyticsServiceDep,
):
    return await service.get_order_status_report()


@router.get(
    "/products/top",
    status_code=status.HTTP_200_OK,
)
async def get_top_products(
    service: AnalyticsServiceDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
):
    return await service.get_top_products(limit)


@router.get(
    "/customers/top",
    status_code=status.HTTP_200_OK,
)
async def get_top_customers(
    service: AnalyticsServiceDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
):
    return await service.get_top_customers(limit)


@router.get(
    "/payments/methods",
    status_code=status.HTTP_200_OK,
)
async def get_payment_method_report(
    service: AnalyticsServiceDep,
):
    return await service.get_payment_method_report()


@router.get(
    "/coupons/performance",
    status_code=status.HTTP_200_OK,
)
async def get_coupon_performance(
    service: AnalyticsServiceDep,
):
    return await service.get_coupon_performance()


@router.get(
    "/sales",
    response_model=SalesReport,
    status_code=status.HTTP_200_OK,
)
async def get_sales_report(
    service: AnalyticsServiceDep,
    start_date: date,
    end_date: date,
    period: Literal["daily", "weekly", "monthly"] = Query(
        default="daily",
    ),
):
    return await service.get_sales_report(
        start_date=start_date,
        end_date=end_date,
        period=period,
    )


@router.get(
    "/sales/export",
    status_code=status.HTTP_200_OK,
)
async def export_sales_report(
    service: AnalyticsServiceDep,
    start_date: date,
    end_date: date,
    period: Literal["daily", "weekly", "monthly"] = Query(
        default="daily",
    ),
    file_format: Literal["csv", "xlsx"] = Query(
        default="xlsx",
        alias="format",
    ),
):
    report = await service.get_sales_report(
        start_date=start_date,
        end_date=end_date,
        period=period,
    )

    headers = [
        "Date",
        "Total Orders",
        "Total Revenue",
        "Total Refunds",
        "Net Revenue",
    ]

    rows = [
        [
            item["date"].isoformat(),
            item["total_orders"],
            str(item["total_revenue"]),
            str(item["total_refunds"]),
            str(item["net_revenue"]),
        ]
        for item in report["items"]
    ]

    rows.append(
        [
            "TOTAL",
            sum(item["total_orders"] for item in report["items"]),
            str(report["total_revenue"]),
            str(report["total_refunds"]),
            str(report["net_revenue"]),
        ]
    )

    content, media_type, filename = build_export_file(
        title=f"sales_report_{period}",
        headers=headers,
        rows=rows,
        file_format=file_format,
    )

    return Response(
        content=content,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )
