from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.modules.users.dependencies import (
    AdminDep,
    UserServiceDep,
)
from app.modules.users.schemas import (
    AdminUserListParams,
    AdminUserListResponse,
    AdminUserUpdate,
    UserRead,
)

router = APIRouter(
    prefix="/admin/users",
    tags=["admin-users"],
)


@router.get(
    "",
    response_model=AdminUserListResponse,
    status_code=status.HTTP_200_OK,
)
async def get_users(
    params: Annotated[AdminUserListParams, Depends()],
    admin: AdminDep,
    service: UserServiceDep,
) -> AdminUserListResponse:
    return await service.admin_get_users(params)


@router.get(
    "/{user_id}",
    response_model=UserRead,
    status_code=status.HTTP_200_OK,
)
async def get_user(
    user_id: UUID,
    admin: AdminDep,
    service: UserServiceDep,
) -> UserRead:
    return await service.admin_get_user(user_id)


@router.patch(
    "/{user_id}",
    response_model=UserRead,
    status_code=status.HTTP_200_OK,
)
async def update_user(
    user_id: UUID,
    data: AdminUserUpdate,
    admin: AdminDep,
    service: UserServiceDep,
) -> UserRead:
    return await service.admin_update_user(
        user_id=user_id,
        admin=admin,
        data=data,
    )
