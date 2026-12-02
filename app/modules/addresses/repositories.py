
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.addresses.models import Address


class AddressRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def create(self, address: Address) -> Address:
        self.db_session.add(address)
        await self.db_session.flush()
        await self.db_session.refresh(address)
        return address

    async def get_by_id(
        self,
        address_id: uuid.UUID,
    ) -> Address | None:
        stmt = select(Address).where(Address.id == address_id)
        return await self.db_session.scalar(stmt)

    async def get_by_user(
        self,
        user_id: uuid.UUID,
    ) -> list[Address]:
        stmt = (
            select(Address)
            .where(Address.user_id == user_id)
            .order_by(Address.is_default.desc(), Address.created_at.desc())
        )
        result = await self.db_session.scalars(stmt)
        return list(result.all())

    async def save(self, address: Address) -> Address:
        await self.db_session.flush()
        await self.db_session.refresh(address)
        return address

    async def delete(self, address: Address) -> None:
        await self.db_session.delete(address)
        await self.db_session.flush()
