
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.modules.cart.dependencies import CartServiceDep
from app.modules.cart.schemas import (
    CartItemAdd,
    CartItemUpdate,
    CartRead,
)
from app.modules.users.dependencies import CurrentUserDep


router = APIRouter(
    prefix="/cart",
    tags=["Cart"],
)


@router.get(
    "",
    response_model=CartRead,
    status_code=status.HTTP_200_OK,
)
async def get_cart(
    current_user: CurrentUserDep,
    service: CartServiceDep,
) -> CartRead:
    return await service.get_cart(current_user.id)


@router.post(
    "/items",
    response_model=CartRead,
    status_code=status.HTTP_200_OK,
)
async def add_cart_item(
    data: CartItemAdd,
    current_user: CurrentUserDep,
    service: CartServiceDep,
) -> CartRead:
    if data.bundle_id is not None:
        return await service.add_bundle(
            user_id=current_user.id,
            bundle_id=data.bundle_id,
            quantity=data.quantity,
        )

    return await service.add_item(
        user_id=current_user.id,
        product_id=data.product_id,
        quantity=data.quantity,
        variant_id=data.variant_id,
    )


@router.patch("/items/{item_id}")
async def update_cart_item(
    item_id: UUID,
    data: CartItemUpdate,
    current_user: CurrentUserDep,
    service: CartServiceDep,
) -> CartRead:
    return await service.update_item(
        user_id=current_user.id,
        item_id=item_id,
        quantity=data.quantity,
    )


@router.delete("/items/{item_id}")
async def remove_cart_item(
    item_id: UUID,
    current_user: CurrentUserDep,
    service: CartServiceDep,
) -> CartRead:
    return await service.remove_item(
        user_id=current_user.id,
        item_id=item_id,
    )
