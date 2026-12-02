
from typing import Annotated
from uuid import UUID
from urllib.parse import parse_qs

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Request,
    status,
)

from app.modules.payments.dependencies import PaymentServiceDep
from app.modules.payments.schemas import (
    PaymentCreate,
    PaymentInitiateResponse,
    PaymentRead,
    PaymentStatusUpdate,
)
from app.modules.users.dependencies import CurrentUserDep, require_admin


router = APIRouter(
    prefix="/payments",
    tags=["Payments"],
)


async def get_callback_val_id(request: Request) -> str:
    body = await request.body()

    form_data = parse_qs(
        body.decode("utf-8"),
        keep_blank_values=True,
    )

    val_id = (
        request.query_params.get("val_id")
        or form_data.get("val_id", [None])[0]
    )

    if not val_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="SSLCommerz validation ID is missing",
        )

    return val_id


@router.post(
    "/orders/{order_id}",
    response_model=PaymentRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_payment(
    order_id: UUID,
    data: PaymentCreate,
    current_user: CurrentUserDep,
    service: PaymentServiceDep,
) -> PaymentRead:
    return await service.create_payment(
        user_id=current_user.id,
        order_id=order_id,
        data=data,
    )


@router.post(
    "/{payment_id}/initiate",
    response_model=PaymentInitiateResponse,
    status_code=status.HTTP_200_OK,
)
async def initiate_online_payment(
    payment_id: UUID,
    current_user: CurrentUserDep,
    service: PaymentServiceDep,
) -> PaymentInitiateResponse:
    return await service.initiate_online_payment(
        payment_id=payment_id,
        user_id=current_user.id,
    )


@router.post(
    "/sslcommerz/success",
    response_model=PaymentRead,
)
async def sslcommerz_success(
    request: Request,
    service: PaymentServiceDep,
) -> PaymentRead:
    val_id = await get_callback_val_id(request)

    return await service.validate_sslcommerz_payment(val_id)


@router.post("/sslcommerz/ipn")
async def sslcommerz_ipn(
    request: Request,
    service: PaymentServiceDep,
) -> PaymentRead | dict[str, str]:
    body = await request.body()

    parsed_payload = parse_qs(
    body.decode("utf-8"),
    keep_blank_values=True,
)

    if any(len(values) != 1 for values in parsed_payload.values()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Duplicate IPN parameters are not allowed",
        )

    payload = {
        key: values[0]
        for key, values in parsed_payload.items()
    }

    gateway_status = payload.get("status")

    allowed_statuses = {
        "VALID",
        "FAILED",
        "CANCELLED",
        "EXPIRED",
        "UNATTEMPTED",
    }

    if gateway_status not in allowed_statuses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid SSLCommerz transaction status",
        )

    if gateway_status != "VALID":
        return {
            "message": "IPN acknowledged. Payment remains pending.",
            "status": gateway_status,
        }

    if not service.verify_sslcommerz_ipn_signature(payload):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid SSLCommerz IPN signature",
        )

    val_id = payload.get("val_id")

    if not val_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="SSLCommerz validation ID is missing",
        )

    return await service.validate_sslcommerz_payment(val_id)


@router.post(
    "/sslcommerz/fail",
    status_code=status.HTTP_200_OK,
)
async def sslcommerz_fail() -> dict:
    return {
        "message": "Payment failed. Payment status will remain pending until verified."
    }


@router.post(
    "/sslcommerz/cancel",
    status_code=status.HTTP_200_OK,
)
async def sslcommerz_cancel() -> dict:
    return {
        "message": "Payment cancelled. Payment status will remain pending."
    }


@router.get(
    "/orders/{order_id}",
    response_model=PaymentRead,
    status_code=status.HTTP_200_OK,
)
async def get_payment(
    order_id: UUID,
    current_user: CurrentUserDep,
    service: PaymentServiceDep,
) -> PaymentRead:
    return await service.get_payment(
        order_id=order_id,
        user_id=current_user.id,
    )


@router.get(
    "",
    response_model=list[PaymentRead],
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
async def get_all_payments(
    service: PaymentServiceDep,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
) -> list[PaymentRead]:
    payments, _ = await service.get_all_payments(
        page=page,
        page_size=page_size,
    )
    return payments


@router.patch(
    "/{payment_id}/status",
    response_model=PaymentRead,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
async def update_payment_status(
    payment_id: UUID,
    data: PaymentStatusUpdate,
    service: PaymentServiceDep,
) -> PaymentRead:
    return await service.update_status(
        payment_id=payment_id,
        data=data,
    )
