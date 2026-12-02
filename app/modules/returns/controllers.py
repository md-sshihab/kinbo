from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.modules.returns.dependencies import get_return_service
from app.modules.returns.models import ReturnStatus
from app.modules.returns.schemas import (
    ReturnCreate,
    ReturnList,
    ReturnRead,
    ReturnReview,
)
from app.modules.returns.services import ReturnService
from app.modules.users.dependencies import (
    AdminDep,
    CurrentUserDep,
)
from app.modules.users.models import Role


router = APIRouter(
    prefix="/returns",
    tags=["Returns"],
)


ReturnServiceDep = Annotated[
    ReturnService,
    Depends(get_return_service),
]


@router.post(
    "",
    response_model=ReturnRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_return(
    data: ReturnCreate,
    current_user: CurrentUserDep,
    service: ReturnServiceDep,
) -> ReturnRead:
    return await service.create_return(
        user_id=current_user.id,
        data=data,
    )


@router.get(
    "/my",
    response_model=ReturnList,
    status_code=status.HTTP_200_OK,
)
async def get_my_returns(
    current_user: CurrentUserDep,
    service: ReturnServiceDep,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
) -> ReturnList:
    return await service.get_returns(
        user_id=current_user.id,
        page=page,
        page_size=page_size,
    )


@router.get(
    "",
    response_model=ReturnList,
    status_code=status.HTTP_200_OK,
)
async def get_all_returns(
    service: ReturnServiceDep,
    admin: AdminDep,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
) -> ReturnList:
    return await service.get_returns(
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{return_id}",
    response_model=ReturnRead,
    status_code=status.HTTP_200_OK,
)
async def get_return(
    return_id: UUID,
    current_user: CurrentUserDep,
    service: ReturnServiceDep,
) -> ReturnRead:
    return await service.get_return(
        return_id=return_id,
        user_id=(
            None
            if current_user.role == Role.ADMIN
            else current_user.id
        ),
    )


@router.patch(
    "/{return_id}/status",
    response_model=ReturnRead,
    status_code=status.HTTP_200_OK,
)
async def update_return_status(
    return_id: UUID,
    data: ReturnReview,
    service: ReturnServiceDep,
    admin: AdminDep,
) -> ReturnRead:
    return await service.update_status(
        return_id=return_id,
        status=data.status,
        admin_id=admin.id,
        admin_note=data.admin_note,
    )
