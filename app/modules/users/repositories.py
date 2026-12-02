from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models import (
    EmailVerificationToken,
    PasswordResetToken,
    RefreshToken,
    Role,
    User,
)


class UserRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def add(self, user: User) -> User:
        self.db_session.add(user)
        await self.db_session.flush()
        await self.db_session.refresh(user)
        return user

    async def get_by_id(self, user_id: UUID) -> User | None:
        return await self.db_session.get(User, user_id)

    async def get_by_email(self, email: str) -> User | None:
        return await self.db_session.scalar(
            select(User).where(User.email == email)
        )

    async def create_refresh_token(
        self,
        user_id: UUID,
        token_hash: str,
        family_id: UUID,
        expires_at: datetime,
        device_info: str | None = None,
    ) -> RefreshToken:
        refresh_token = RefreshToken(
            user_id=user_id,
            token_hash=token_hash,
            family_id=family_id,
            expires_at=expires_at,
            device_info=device_info,
        )

        self.db_session.add(refresh_token)
        await self.db_session.flush()
        await self.db_session.refresh(refresh_token)
        return refresh_token

    async def get_refresh_token(
        self,
        token_hash: str,
    ) -> RefreshToken | None:
        return await self.db_session.scalar(
            select(RefreshToken)
            .where(RefreshToken.token_hash == token_hash)
            .with_for_update()
        )

    async def revoke_refresh_token(
        self,
        token_id: UUID,
        revoked_at: datetime,
    ) -> None:
        await self.db_session.execute(
            update(RefreshToken)
            .where(
                RefreshToken.id == token_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=revoked_at)
        )


    async def update_refresh_token_last_used(
        self,
        token_id: UUID,
        used_at: datetime,
    ) -> None:
        await self.db_session.execute(
            update(RefreshToken)
            .where(RefreshToken.id == token_id)
            .values(last_used_at=used_at)
        )

    async def revoke_token_family(
        self,
        family_id: UUID,
        revoked_at: datetime,
    ) -> None:
        await self.db_session.execute(
            update(RefreshToken)
            .where(
                RefreshToken.family_id == family_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=revoked_at)
        )


    async def revoke_user_refresh_tokens(
        self,
        user_id: UUID,
        revoked_at: datetime,
    ) -> None:
        await self.db_session.execute(
            update(RefreshToken)
            .where(
                RefreshToken.user_id == user_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=revoked_at)
        )

    async def create_reset_token(
        self,
        user_id: UUID,
        token_hash: str,
        expires_at: datetime,
    ) -> PasswordResetToken:
        await self.db_session.execute(
            delete(PasswordResetToken).where(
                PasswordResetToken.user_id == user_id,
                PasswordResetToken.used_at.is_(None),
            )
        )

        reset_token = PasswordResetToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )

        self.db_session.add(reset_token)
        await self.db_session.flush()
        await self.db_session.refresh(reset_token)
        return reset_token

    async def get_reset_token(
        self,
        token_hash: str,
    ) -> PasswordResetToken | None:
        return await self.db_session.scalar(
            select(PasswordResetToken)
            .where(PasswordResetToken.token_hash == token_hash)
        )

    async def invalidate_reset_tokens(
        self,
        user_id: UUID,
        used_at: datetime,
    ) -> None:
        await self.db_session.execute(
            update(PasswordResetToken)
            .where(
                PasswordResetToken.user_id == user_id,
                PasswordResetToken.used_at.is_(None),
            )
            .values(used_at=used_at)
        )


    async def create_verification_token(
        self,
        user_id: UUID,
        token_hash: str,
        expires_at: datetime,
    ) -> EmailVerificationToken:
        await self.db_session.execute(
            delete(EmailVerificationToken).where(
                EmailVerificationToken.user_id == user_id,
                EmailVerificationToken.verified_at.is_(None),
            )
        )

        verification_token = EmailVerificationToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )

        self.db_session.add(verification_token)
        await self.db_session.flush()
        await self.db_session.refresh(verification_token)
        return verification_token

    async def get_verification_token(
        self,
        token_hash: str,
    ) -> EmailVerificationToken | None:
        return await self.db_session.scalar(
            select(EmailVerificationToken).where(
                EmailVerificationToken.token_hash == token_hash
            )
        )

    async def invalidate_verification_tokens(
        self,
        user_id: UUID,
        verified_at: datetime,
    ) -> None:
        await self.db_session.execute(
            update(EmailVerificationToken)
            .where(
                EmailVerificationToken.user_id == user_id,
                EmailVerificationToken.verified_at.is_(None),
            )
            .values(verified_at=verified_at)
        )

    async def get_users(
        self,
        search: str | None = None,
        role: Role | None = None,
        is_active: bool | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[User], int]:
        query = select(User)
        count_query = select(func.count(User.id))

        if search:
            search_filter = or_(
                User.full_name.ilike(f"%{search}%"),
                User.email.ilike(f"%{search}%"),
                User.phone.ilike(f"%{search}%"),
            )
            query = query.where(search_filter)
            count_query = count_query.where(search_filter)

        if role is not None:
            query = query.where(User.role == role)
            count_query = count_query.where(User.role == role)

        if is_active is not None:
            query = query.where(User.is_active == is_active)
            count_query = count_query.where(
                User.is_active == is_active
            )

        total = await self.db_session.scalar(count_query)

        result = await self.db_session.scalars(
            query
            .order_by(User.created_at.desc())
            .offset(skip)
            .limit(limit)
        )

        return list(result.all()), total or 0


    async def get_user_details(
        self,
        user_id: UUID,
    ) -> User | None:
        return await self.db_session.scalar(
            select(User).where(User.id == user_id)
        )
