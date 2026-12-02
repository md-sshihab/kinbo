
import uuid

from app.core.exceptions.errors import NotFoundError
from app.modules.addresses.models import Address
from app.modules.addresses.repositories import AddressRepository
from app.modules.addresses.schemas import (
    AddressCreate,
    AddressRead,
    AddressUpdate,
)


class AddressService:
    def __init__(self, repo: AddressRepository):
        self.repo = repo

    async def create(
        self,
        user_id: uuid.UUID,
        data: AddressCreate,
    ) -> AddressRead:
        address_data = data.model_dump()
        is_default = address_data.pop("is_default")

        existing = await self.repo.get_by_user(user_id)

        if is_default or not existing:
            for address in existing:
                address.is_default = False
                await self.repo.save(address)

            is_default = True

        address = Address(
            user_id=user_id,
            is_default=is_default,
            **address_data,
        )

        address = await self.repo.create(address)
        return AddressRead.model_validate(address)

    async def get_all(
        self,
        user_id: uuid.UUID,
    ) -> list[AddressRead]:
        addresses = await self.repo.get_by_user(user_id)
        return [AddressRead.model_validate(item) for item in addresses]

    async def get_by_id(
        self,
        user_id: uuid.UUID,
        address_id: uuid.UUID,
    ) -> AddressRead:
        address = await self.repo.get_by_id(address_id)

        if address is None or address.user_id != user_id:
            raise NotFoundError("Address", str(address_id))

        return AddressRead.model_validate(address)

    async def update(
        self,
        user_id: uuid.UUID,
        address_id: uuid.UUID,
        data: AddressUpdate,
    ) -> AddressRead:
        address = await self.repo.get_by_id(address_id)

        if address is None or address.user_id != user_id:
            raise NotFoundError("Address", str(address_id))

        for field, value in data.model_dump(exclude_unset=True).items():
            if value is None and field != "postal_code":
                raise ValueError(f"{field} cannot be null")
            setattr(address, field, value)

        address = await self.repo.save(address)
        return AddressRead.model_validate(address)

    async def set_default(
        self,
        user_id: uuid.UUID,
        address_id: uuid.UUID,
    ) -> AddressRead:
        address = await self.repo.get_by_id(address_id)

        if address is None or address.user_id != user_id:
            raise NotFoundError("Address", str(address_id))

        addresses = await self.repo.get_by_user(user_id)

        for item in addresses:
            item.is_default = item.id == address_id
            await self.repo.save(item)

        return AddressRead.model_validate(address)

    async def delete(
        self,
        user_id: uuid.UUID,
        address_id: uuid.UUID,
    ) -> None:
        address = await self.repo.get_by_id(address_id)

        if address is None or address.user_id != user_id:
            raise NotFoundError("Address", str(address_id))

        await self.repo.delete(address)
