
import uuid
import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from app.core.exceptions.errors import (
    ConflictError,
    NotFoundError,
    UnauthorizedError,
)
from app.core.config import get_settings
from app.core.email import EmailService
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.modules.users.models import RefreshToken, Role, User
from app.modules.users.repositories import UserRepository
from app.modules.users.schemas import (
    AccountDeactivationResponse,
    ChangePasswordRequest,
    EmailVerificationResponse,
    ForgotPasswordRequest,
    LogoutResponse,
    PasswordResetResponse,
    ResendVerificationRequest,
    ResetPasswordRequest,
    Token,
    UserCreate,
    UserRead,
    UserUpdate,
    VerifyEmailRequest,
    AdminUserListParams,
    AdminUserListResponse,
    AdminUserUpdate,
)


class UserService:
    def __init__(self, repo: UserRepository) -> None:
        self.repo = repo

    def _generate_refresh_token(self) -> str:
        return secrets.token_urlsafe(64)

    def _hash_refresh_token(self, token: str) -> str:
        return hashlib.sha256(
            token.encode("utf-8")
        ).hexdigest()

    async def _issue_refresh_token(
        self,
        user_id: uuid.UUID,
        family_id: uuid.UUID | None = None,
        device_info: str | None = None,
    ) -> str:
        settings = get_settings()

        raw_token = self._generate_refresh_token()

        await self.repo.create_refresh_token(
            user_id=user_id,
            token_hash=self._hash_refresh_token(raw_token),
            family_id=family_id or uuid.uuid4(),
            expires_at=datetime.now(UTC) + timedelta(
                days=settings.REFRESH_TOKEN_DAYS
            ),
            device_info=device_info,
        )

        return raw_token

    async def register(self, data: UserCreate) -> UserRead:
        email = data.email.lower()

        existing_user = await self.repo.get_by_email(email)

        if existing_user:
            raise ConflictError(
                resource="User",
                key=email,
            )

        user = User(
            full_name=data.full_name,
            phone=data.phone,
            email=email,
            password=hash_password(data.password),
            is_email_verified=False,
        )

        created_user = await self.repo.add(user)

        settings = get_settings()

        if settings.SMTP_ENABLED:
            raw_token = secrets.token_urlsafe(32)
            token_hash = hashlib.sha256(
                raw_token.encode()
            ).hexdigest()

            expires_at = datetime.now(UTC) + timedelta(
                hours=24
            )

            await self.repo.create_verification_token(
                user_id=created_user.id,
                token_hash=token_hash,
                expires_at=expires_at,
            )

            email_body = (
                f"Hello {created_user.full_name},\n\n"
                "Welcome to Kinbo!\n\n"
                "Please verify your email using this token:\n"
                f"{raw_token}\n\n"
                "This token expires in 24 hours and can "
                "only be used once.\n\n"
                "Send a POST request to:\n"
                f"{settings.BACKEND_PUBLIC_URL}/api/v1/auth/verify-email\n\n"
                'JSON body:\n{"token": "YOUR_TOKEN"}\n\n'
                "Thank you,\nKinbo Team"
            )

            try:
                await EmailService().send_email(
                    to_email=created_user.email,
                    subject="Kinbo - Verify Your Email",
                    body=email_body,
                )
            except Exception:
                import logging
                logging.getLogger(__name__).exception(
                    "Email verification email failed"
                )

        return UserRead.model_validate(created_user)

    async def login(self, email: str, password: str) -> Token:
        user = await self.repo.get_by_email(
            email=email.lower()
        )

        if user is None or not verify_password(
            password,
            user.password,
        ):
            raise UnauthorizedError(
                "Invalid email or password"
            )

        if not user.is_active:
            raise UnauthorizedError(
                "User account is inactive"
            )

        if not user.is_email_verified:
            raise UnauthorizedError(
                "Please verify your email before logging in"
            )

        refresh_token = await self._issue_refresh_token(
            user_id=user.id,
        )

        return Token(
            access_token=create_access_token(str(user.id),user.token_version,),
            refresh_token=refresh_token,
            token_type="bearer",
        )

    async def refresh_access_token(
        self,
        raw_token: str,
    ) -> Token:
        token_hash = self._hash_refresh_token(raw_token)

        stored_token = await self.repo.get_refresh_token(
            token_hash
        )

        if stored_token is None:
            raise UnauthorizedError(
                "Invalid refresh token"
            )

        now = datetime.now(UTC)

        # Detect reuse of a revoked token.
        if stored_token.revoked_at is not None:
            await self.repo.revoke_token_family(
                stored_token.family_id,
                now,
            )
            await self.repo.db_session.commit()

            raise UnauthorizedError(
                "Refresh token reuse detected. Please login again."
            )

        # Check token expiration.
        if stored_token.expires_at <= now:
            raise UnauthorizedError(
                "Refresh token expired. Please login again."
            )
        user = await self.repo.get_by_id(
            stored_token.user_id
        )

        if user is None or not user.is_active:
            await self.repo.revoke_token_family(
                stored_token.family_id,
                now,
            )
            await self.repo.db_session.commit()

            raise UnauthorizedError(
                "User account is inactive"
            )

        await self.repo.update_refresh_token_last_used(
            token_id=stored_token.id,
            used_at=now,
        )

        # Revoke the old token.
        await self.repo.revoke_refresh_token(
            stored_token.id,
            now,
        )

        # Issue a new token in the same family.
        new_refresh_token = await self._issue_refresh_token(
            user_id=user.id,
            family_id=stored_token.family_id,
            device_info=stored_token.device_info,
        )

        return Token(
            access_token=create_access_token(str(user.id),user.token_version,),
            refresh_token=new_refresh_token,
            token_type="bearer",
        )


    async def logout(
        self,
        raw_token: str,
    ) -> LogoutResponse:
        token_hash = self._hash_refresh_token(raw_token)

        stored_token = await self.repo.get_refresh_token(
            token_hash
        )

        if stored_token is not None and stored_token.revoked_at is None:
            await self.repo.revoke_refresh_token(
                stored_token.id,
                datetime.now(UTC),
            )

        return LogoutResponse(
            message="Logged out successfully."
        )

    async def get_user_by_token(self, token: str) -> User:
        payload = decode_access_token(token)

        if payload is None:
            raise UnauthorizedError(
                "Invalid or expired access token"
            )

        user_id = payload.get("sub")

        if not user_id:
            raise UnauthorizedError(
                "Invalid access token payload"
            )

        try:
            parsed_user_id = uuid.UUID(user_id)
        except (ValueError, TypeError, AttributeError):
            raise UnauthorizedError(
                "Invalid access token payload"
            )

        user = await self.repo.get_by_id(
            user_id=parsed_user_id
        )

        if user is None:
            raise UnauthorizedError(
                "User not found"
            )

        if not user.is_active:
            raise UnauthorizedError(
                "User account is inactive"
            )

        token_version = payload.get("ver")

        if (
            not isinstance(token_version, int)
            or isinstance(token_version, bool)
            or token_version != user.token_version
        ):
            raise UnauthorizedError(
                "Access token has been revoked. Please login again."
            )

        return user



    async def verify_email(
        self,
        data: VerifyEmailRequest,
    ) -> EmailVerificationResponse:
        token_hash = hashlib.sha256(
            data.token.encode()
        ).hexdigest()

        verification_token = (
            await self.repo.get_verification_token(token_hash)
        )

        now = datetime.now(UTC)

        if (
            verification_token is None
            or verification_token.verified_at is not None
            or verification_token.expires_at <= now
        ):
            raise UnauthorizedError(
                "Invalid or expired email verification token"
            )

        user = await self.repo.get_by_id(
            verification_token.user_id
        )

        if user is None or not user.is_active:
            raise UnauthorizedError(
                "Invalid email verification token"
            )

        user.is_email_verified = True

        await self.repo.invalidate_verification_tokens(
            user_id=user.id,
            verified_at=now,
        )

        await self.repo.db_session.flush()

        return EmailVerificationResponse(
            message="Email verified successfully."
        )

    async def resend_verification(
        self,
        data: ResendVerificationRequest,
    ) -> EmailVerificationResponse:
        message = (
            "If an unverified account exists with this email, "
            "a verification email has been sent."
        )

        settings = get_settings()

        if not settings.SMTP_ENABLED:
            return EmailVerificationResponse(message=message)

        user = await self.repo.get_by_email(
            data.email.lower()
        )

        if (
            user is None
            or not user.is_active
            or user.is_email_verified
        ):
            return EmailVerificationResponse(message=message)

        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(
            raw_token.encode()
        ).hexdigest()

        expires_at = datetime.now(UTC) + timedelta(hours=24)

        await self.repo.create_verification_token(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at,
        )

        email_body = (
            f"Hello {user.full_name},\n\n"
            "Here is your new email verification token:\n"
            f"{raw_token}\n\n"
            "This token expires in 24 hours and can "
            "only be used once.\n\n"
            "Send a POST request to:\n"
            f"{settings.BACKEND_PUBLIC_URL}/api/v1/auth/verify-email\n\n"
            'JSON body:\n{"token": "YOUR_TOKEN"}\n\n'
            "Thank you,\nKinbo Team"
        )

        try:
            await EmailService().send_email(
                to_email=user.email,
                subject="Kinbo - Verify Your Email",
                body=email_body,
            )
        except Exception:
            import logging
            logging.getLogger(__name__).exception(
                "Resend verification email failed"
            )

        return EmailVerificationResponse(message=message)

    async def update_profile(
        self,
        user: User,
        data: UserUpdate,
    ) -> UserRead:
        update_data = data.model_dump(
            exclude_unset=True,
        )

        if not update_data:
            raise ConflictError(
                resource="User",
                key="No profile fields provided",
            )

        for field, value in update_data.items():
            setattr(user, field, value)

        await self.repo.db_session.flush()
        await self.repo.db_session.refresh(user)

        return UserRead.model_validate(user)

    async def deactivate_account(
        self,
        user: User,
    ) -> AccountDeactivationResponse:
        if not user.is_active:
            raise UnauthorizedError(
                "User account is already inactive"
            )

        user.is_active = False


        user.token_version += 1

        await self.repo.revoke_user_refresh_tokens(
            user_id=user.id,
            revoked_at=datetime.now(UTC),
        )

        await self.repo.db_session.flush()

        return AccountDeactivationResponse(
            message="Account deactivated successfully."
        )

    async def forgot_password(
        self,
        data: ForgotPasswordRequest,
    ) -> PasswordResetResponse:
        message = (
            "If an account exists with this email, "
            "password reset instructions have been sent."
        )

        settings = get_settings()

        if not settings.SMTP_ENABLED:
            return PasswordResetResponse(message=message)

        user = await self.repo.get_by_email(
            data.email.lower()
        )

        if user is None or not user.is_active:
            return PasswordResetResponse(message=message)

        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(
            raw_token.encode()
        ).hexdigest()

        expires_at = datetime.now(UTC) + timedelta(
            minutes=15
        )

        await self.repo.create_reset_token(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at,
        )

        email_body = (
            f"Hello {user.full_name},\n\n"
            "We received a request to reset your password.\n\n"
            f"Your password reset token is:\n{raw_token}\n\n"
            "This token expires in 15 minutes and can "
            "only be used once.\n\n"
            "To reset your password, send a POST request to:\n"
            f"{settings.BACKEND_PUBLIC_URL}/api/v1/auth/reset-password\n\n"
            "JSON body:\n"
            '{"token": "YOUR_TOKEN", '
            '"new_password": "YOUR_NEW_PASSWORD"}\n\n'
            "If you did not request this, ignore this email."
        )

        try:
            await EmailService().send_email(
                to_email=user.email,
                subject="Kinbo - Password Reset",
                body=email_body,
            )
        except Exception:
            import logging
            logging.getLogger(__name__).exception(
                "Password reset email failed"
            )

        return PasswordResetResponse(message=message)


    async def change_password(
        self,
        user: User,
        data: ChangePasswordRequest,
    ) -> PasswordResetResponse:
        if not verify_password(
            data.current_password,
            user.password,
        ):
            raise UnauthorizedError(
                "Current password is incorrect"
            )

        if data.current_password == data.new_password:
            raise ConflictError(
                resource="Password",
                key="New password must be different from current password",
            )

        user.password = hash_password(data.new_password)

        user.token_version += 1

        await self.repo.revoke_user_refresh_tokens(
            user_id=user.id,
            revoked_at=datetime.now(UTC),
        )

        await self.repo.revoke_user_refresh_tokens(
            user_id=user.id,
            revoked_at=datetime.now(UTC),
        )

        await self.repo.db_session.flush()

        return PasswordResetResponse(
            message="Password changed successfully."
        )

    async def reset_password(
        self,
        data: ResetPasswordRequest,
    ) -> PasswordResetResponse:
        token_hash = hashlib.sha256(
            data.token.encode()
        ).hexdigest()

        reset_token = await self.repo.get_reset_token(
            token_hash
        )

        now = datetime.now(UTC)

        if (
            reset_token is None
            or reset_token.used_at is not None
            or reset_token.expires_at <= now
        ):
            raise UnauthorizedError(
                "Invalid or expired password reset token"
            )

        user = await self.repo.get_by_id(
            reset_token.user_id
        )

        if user is None or not user.is_active:
            raise UnauthorizedError(
                "Invalid password reset request"
            )

        user.password = hash_password(data.new_password)
        user.token_version += 1

        await self.repo.revoke_user_refresh_tokens(
            user_id=user.id,
            revoked_at=now,
        )

        await self.repo.db_session.flush()
        await self.repo.invalidate_reset_tokens(
            user_id=user.id,
            used_at=now,
        )

        return PasswordResetResponse(
            message="Password has been reset successfully."
        )

    async def admin_get_users(
        self,
        params: AdminUserListParams,
    ) -> AdminUserListResponse:
        skip = (params.page - 1) * params.page_size

        users, total = await self.repo.get_users(
            search=params.search,
            role=params.role,
            is_active=params.is_active,
            skip=skip,
            limit=params.page_size,
        )

        total_pages = (
            (total + params.page_size - 1)
            // params.page_size
        )

        return AdminUserListResponse(
            items=[
                UserRead.model_validate(user)
                for user in users
            ],
            total=total,
            page=params.page,
            page_size=params.page_size,
            total_pages=total_pages,
        )

    async def admin_get_user(
        self,
        user_id: uuid.UUID,
    ) -> UserRead:
        user = await self.repo.get_user_details(user_id)

        if not user:
            raise NotFoundError(
                resource="User",
                key=str(user_id),
            )

        return UserRead.model_validate(user)

    async def admin_update_user(
        self,
        user_id: uuid.UUID,
        admin: User,
        data: AdminUserUpdate,
    ) -> UserRead:
        if user_id == admin.id:
            raise ConflictError(
                resource="User",
                key="Cannot modify your own account",
            )

        user = await self.repo.get_user_details(user_id)

        if not user:
            raise NotFoundError(
                resource="User",
                key=str(user_id),
            )

        update_data = data.model_dump(exclude_unset=True)

        if not update_data:
            raise ConflictError(
                resource="User",
                key="No update fields provided",
            )

        for field, value in update_data.items():
            setattr(user, field, value)

        await self.repo.db_session.flush()
        await self.repo.db_session.refresh(user)

        return UserRead.model_validate(user)
