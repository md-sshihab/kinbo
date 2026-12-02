
import uuid

from fastapi import APIRouter, Response, status

from app.modules.addresses.dependencies import AddressServiceDep
from app.modules.addresses.schemas import (
    AddressCreate,
    AddressRead,
    AddressUpdate,
)
from app.modules.users.dependencies import CurrentUserDep


router = APIRouter(
    prefix="/addresses",
    tags=["Addresses"],
)


@router.post(
    "",
    response_model=AddressRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_address(
    data: AddressCreate,
    current_user: CurrentUserDep,
    service: AddressServiceDep,
):
    return await service.create(current_user.id, data)


@router.get(
    "",
    response_model=list[AddressRead],
)
async def get_addresses(
    current_user: CurrentUserDep,
    service: AddressServiceDep,
):
    return await service.get_all(current_user.id)


@router.get(
    "/{address_id}",
    response_model=AddressRead,
)
async def get_address(
    address_id: uuid.UUID,
    current_user: CurrentUserDep,
    service: AddressServiceDep,
):
    return await service.get_by_id(current_user.id, address_id)


@router.patch(
    "/{address_id}",
    response_model=AddressRead,
)
async def update_address(
    address_id: uuid.UUID,
    data: AddressUpdate,
    current_user: CurrentUserDep,
    service: AddressServiceDep,
):
    return await service.update(current_user.id, address_id, data)


@router.patch(
    "/{address_id}/default",
    response_model=AddressRead,
)
async def set_default_address(
    address_id: uuid.UUID,
    current_user: CurrentUserDep,
    service: AddressServiceDep,
):
    return await service.set_default(current_user.id, address_id)


@router.delete(
    "/{address_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_address(
    address_id: uuid.UUID,
    current_user: CurrentUserDep,
    service: AddressServiceDep,
):
    await service.delete(current_user.id, address_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
