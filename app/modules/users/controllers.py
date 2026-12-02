
from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from fastapi.security import OAuth2PasswordRequestForm



from app.core.rate_limit import limiter

from app.modules.users.dependencies import (
    UserServiceDep,
    CurrentUserDep,
)
from app.modules.users.schemas import (
    AccountDeactivationResponse,
    ChangePasswordRequest,
    EmailVerificationResponse,
    ForgotPasswordRequest,
    PasswordResetResponse,
    ResendVerificationRequest,
    ResetPasswordRequest,
    Token,
    RefreshTokenRequest,
    UserCreate,
    UserRead,
    UserUpdate,
    VerifyEmailRequest,
    LogoutResponse,
)

router: APIRouter = APIRouter(
    prefix="/auth",
    tags=["auth"],
)


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("3/hour")
async def register(
    request: Request,
    data: UserCreate,
    service: UserServiceDep,
) -> UserRead:
    return await service.register(data)


@router.post(
    "/login",
    response_model=Token,
    status_code=status.HTTP_200_OK,
)
@limiter.limit("5/minute")
async def login(
    request: Request,
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    service: UserServiceDep,
) -> Token:
    return await service.login(
        email=form.username,
        password=form.password,
    )


@router.post(
    "/refresh",
    response_model=Token,
    status_code=status.HTTP_200_OK,
)
@limiter.limit("10/minute")
async def refresh_token(
    request: Request,
    data: RefreshTokenRequest,
    service: UserServiceDep,
) -> Token:
    return await service.refresh_access_token(
        raw_token=data.refresh_token,
    )



@router.post(
    "/logout",
    response_model=LogoutResponse,
    status_code=status.HTTP_200_OK,
)
async def logout(
    data: RefreshTokenRequest,
    service: UserServiceDep,
) -> LogoutResponse:
    return await service.logout(
        raw_token=data.refresh_token,
    )


@router.get(
    "/me",
    response_model=UserRead,
)
async def me(
    user: CurrentUserDep,
) -> UserRead:
    return UserRead.model_validate(user)


@router.delete(
    "/me",
    response_model=AccountDeactivationResponse,
    status_code=status.HTTP_200_OK,
)
async def deactivate_account(
    user: CurrentUserDep,
    service: UserServiceDep,
) -> AccountDeactivationResponse:
    return await service.deactivate_account(user)


@router.patch(
    "/me",
    response_model=UserRead,
    status_code=status.HTTP_200_OK,
)
async def update_profile(
    data: UserUpdate,
    user: CurrentUserDep,
    service: UserServiceDep,
) -> UserRead:
    return await service.update_profile(
        user=user,
        data=data,
    )


@router.post(
    "/forgot-password",
    response_model=PasswordResetResponse,
    status_code=status.HTTP_200_OK,
)
@limiter.limit("3/hour")
async def forgot_password(
    request: Request,
    data: ForgotPasswordRequest,
    service: UserServiceDep,
) -> PasswordResetResponse:
    return await service.forgot_password(data)




@router.post(
    "/reset-password",
    response_model=PasswordResetResponse,
    status_code=status.HTTP_200_OK,
)
@limiter.limit("5/hour")
async def reset_password(
    request: Request,
    data: ResetPasswordRequest,
    service: UserServiceDep,
) -> PasswordResetResponse:
    return await service.reset_password(data)



@router.put(
    "/change-password",
    response_model=PasswordResetResponse,
    status_code=status.HTTP_200_OK,
)
async def change_password(
    data: ChangePasswordRequest,
    user: CurrentUserDep,
    service: UserServiceDep,
) -> PasswordResetResponse:
    return await service.change_password(
        user=user,
        data=data,
    )


@router.post(
    "/verify-email",
    response_model=EmailVerificationResponse,
    status_code=status.HTTP_200_OK,
)
@limiter.limit("5/hour")
async def verify_email(
    request: Request,
    data: VerifyEmailRequest,
    service: UserServiceDep,
) -> EmailVerificationResponse:
    return await service.verify_email(data)




@router.post(
    "/resend-verification",
    response_model=EmailVerificationResponse,
    status_code=status.HTTP_200_OK,
)
@limiter.limit("3/hour")
async def resend_verification(
    request: Request,
    data: ResendVerificationRequest,
    service: UserServiceDep,
) -> EmailVerificationResponse:
    return await service.resend_verification(data)
