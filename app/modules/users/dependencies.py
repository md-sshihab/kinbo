from typing import Annotated, TypeAlias

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer

from app.core.exceptions.errors import ForbiddenError
from app.db.session import SessionDep
from app.modules.users.models import Role, User
from app.modules.users.repositories import UserRepository
from app.modules.users.services import UserService


def get_user_service(session: SessionDep) -> UserService:
    return UserService(repo=UserRepository(session))


UserServiceDep: TypeAlias = Annotated[  # noqa: UP040
    UserService,
    Depends(dependency=get_user_service),
]


oauth2_schema: OAuth2PasswordBearer = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/login"
)


async def get_current_user(
    token: Annotated[str, Depends(dependency=oauth2_schema)], service: UserServiceDep
) -> User:
    return await service.get_user_by_token(token)


CurrentUserDep: TypeAlias = Annotated[User, Depends(dependency=get_current_user)]  # noqa: UP040


async def require_admin(
    user: CurrentUserDep,
) -> User:
    if user.role != Role.ADMIN:
        raise ForbiddenError("Admin only")

    return user


AdminDep = Annotated[
    User,
    Depends(require_admin),
]
