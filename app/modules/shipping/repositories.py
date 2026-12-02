import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.shipping.models import (
    ShippingArea,
    ShippingRate,
    ShippingZone,
)
from sqlalchemy.orm import selectinload


class ShippingRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    # Zones
    async def create_zone(self, zone: ShippingZone) -> ShippingZone:
        self.db_session.add(zone)
        await self.db_session.flush()
        await self.db_session.refresh(zone)
        return zone

    async def get_zone(self, zone_id: uuid.UUID) -> ShippingZone | None:
        stmt = select(ShippingZone).where(ShippingZone.id == zone_id)
        return await self.db_session.scalar(stmt)

    async def get_zone_by_name(self, name: str) -> ShippingZone | None:
        stmt = select(ShippingZone).where(ShippingZone.name == name)
        return await self.db_session.scalar(stmt)

    async def get_zones(self) -> list[ShippingZone]:
        stmt = select(ShippingZone).order_by(ShippingZone.name)
        result = await self.db_session.scalars(stmt)
        return list(result.all())

    async def save_zone(self, zone: ShippingZone) -> ShippingZone:
        await self.db_session.flush()
        await self.db_session.refresh(zone)
        return zone

    async def delete_zone(self, zone: ShippingZone) -> None:
        await self.db_session.delete(zone)
        await self.db_session.flush()

    # Areas
    async def create_area(self, area: ShippingArea) -> ShippingArea:
        self.db_session.add(area)
        await self.db_session.flush()
        await self.db_session.refresh(area)
        return area

    async def get_area(self, area_id: uuid.UUID) -> ShippingArea | None:
        stmt = select(ShippingArea).where(ShippingArea.id == area_id)
        return await self.db_session.scalar(stmt)

    async def get_area_by_name(self, name: str) -> ShippingArea | None:
        stmt = (
            select(ShippingArea)
            .where(ShippingArea.name.ilike(name.strip()))
            .options(
                selectinload(ShippingArea.zone).selectinload(
                    ShippingZone.rate
                )
            )
        )
        return await self.db_session.scalar(stmt)
    async def get_areas_by_zone(
        self,
        zone_id: uuid.UUID,
    ) -> list[ShippingArea]:
        stmt = (
            select(ShippingArea)
            .where(ShippingArea.zone_id == zone_id)
            .order_by(ShippingArea.name)
        )
        result = await self.db_session.scalars(stmt)
        return list(result.all())

    async def delete_area(self, area: ShippingArea) -> None:
        await self.db_session.delete(area)
        await self.db_session.flush()

    # Rates
    async def create_rate(self, rate: ShippingRate) -> ShippingRate:
        self.db_session.add(rate)
        await self.db_session.flush()
        await self.db_session.refresh(rate)
        return rate

    async def get_rate_by_zone(
        self,
        zone_id: uuid.UUID,
    ) -> ShippingRate | None:
        stmt = select(ShippingRate).where(
            ShippingRate.zone_id == zone_id
        )
        return await self.db_session.scalar(stmt)

    async def save_rate(self, rate: ShippingRate) -> ShippingRate:
        await self.db_session.flush()
        await self.db_session.refresh(rate)
        return rate
