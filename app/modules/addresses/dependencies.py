
from typing import Annotated

from fastapi import Depends

from app.db.session import SessionDep
from app.modules.addresses.repositories import AddressRepository
from app.modules.addresses.services import AddressService


def get_address_service(
    session: SessionDep,
) -> AddressService:
    repo = AddressRepository(session)
    return AddressService(repo)


AddressServiceDep = Annotated[
    AddressService,
    Depends(get_address_service),
]
