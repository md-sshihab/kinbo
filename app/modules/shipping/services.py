
import uuid
from decimal import Decimal

from app.core.exceptions.errors import ConflictError, NotFoundError
from app.modules.audit_logs.repositories import AuditLogRepository
from app.modules.shipping.models import (
    ShippingArea,
    ShippingRate,
    ShippingZone,
)
from app.modules.shipping.repositories import ShippingRepository
from app.modules.shipping.schemas import (
    ShippingAreaCreate,
    ShippingAreaRead,
    ShippingRateCreate,
    ShippingRateRead,
    ShippingRateUpdate,
    ShippingZoneCreate,
    ShippingZoneRead,
    ShippingZoneUpdate,
)


class ShippingService:
    def __init__(
        self,
        repo: ShippingRepository,
        audit_repo: AuditLogRepository,
    ):
        self.repo = repo
        self.audit_repo = audit_repo

    @staticmethod
    def _serialize(value):
        if isinstance(value, Decimal):
            return str(value)
        if isinstance(value, uuid.UUID):
            return str(value)
        return value

    # Zones
    async def create_zone(
        self,
        data: ShippingZoneCreate,
        admin_id: uuid.UUID,
    ) -> ShippingZoneRead:
        existing = await self.repo.get_zone_by_name(data.name)

        if existing:
            raise ConflictError("Shipping zone", data.name)

        zone = ShippingZone(**data.model_dump())
        zone = await self.repo.create_zone(zone)

        await self.audit_repo.create(
            {
                "admin_id": admin_id,
                "action": "CREATE",
                "resource_type": "SHIPPING_ZONE",
                "resource_id": str(zone.id),
                "description": f"Admin created shipping zone {zone.name}",
                "new_values": {
                    "name": zone.name,
                    "is_active": zone.is_active,
                },
            }
        )

        return ShippingZoneRead.model_validate(zone)

    async def get_zones(self) -> list[ShippingZoneRead]:
        zones = await self.repo.get_zones()
        return [ShippingZoneRead.model_validate(zone) for zone in zones]

    async def get_zone(
        self,
        zone_id: uuid.UUID,
    ) -> ShippingZoneRead:
        zone = await self.repo.get_zone(zone_id)

        if zone is None:
            raise NotFoundError("Shipping zone", str(zone_id))

        return ShippingZoneRead.model_validate(zone)

    async def update_zone(
        self,
        zone_id: uuid.UUID,
        data: ShippingZoneUpdate,
        admin_id: uuid.UUID,
    ) -> ShippingZoneRead:
        zone = await self.repo.get_zone(zone_id)

        if zone is None:
            raise NotFoundError("Shipping zone", str(zone_id))

        update_data = data.model_dump(exclude_unset=True)

        old_values = {
            field: self._serialize(getattr(zone, field))
            for field in update_data
        }

        if "name" in update_data:
            existing = await self.repo.get_zone_by_name(
                update_data["name"]
            )

            if existing and existing.id != zone_id:
                raise ConflictError(
                    "Shipping zone",
                    update_data["name"],
                )

        for field, value in update_data.items():
            if value is None:
                raise ValueError(f"{field} cannot be null")
            setattr(zone, field, value)

        zone = await self.repo.save_zone(zone)

        new_values = {
            field: self._serialize(getattr(zone, field))
            for field in update_data
        }

        await self.audit_repo.create(
            {
                "admin_id": admin_id,
                "action": "UPDATE",
                "resource_type": "SHIPPING_ZONE",
                "resource_id": str(zone.id),
                "description": f"Admin updated shipping zone {zone.name}",
                "old_values": old_values,
                "new_values": new_values,
            }
        )

        return ShippingZoneRead.model_validate(zone)

    async def delete_zone(
        self,
        zone_id: uuid.UUID,
        admin_id: uuid.UUID,
    ) -> None:
        zone = await self.repo.get_zone(zone_id)

        if zone is None:
            raise NotFoundError("Shipping zone", str(zone_id))

        await self.audit_repo.create(
            {
                "admin_id": admin_id,
                "action": "DELETE",
                "resource_type": "SHIPPING_ZONE",
                "resource_id": str(zone.id),
                "description": f"Admin deleted shipping zone {zone.name}",
                "old_values": {
                    "name": zone.name,
                    "is_active": zone.is_active,
                },
            }
        )

        await self.repo.delete_zone(zone)

    # Areas
    async def create_area(
        self,
        zone_id: uuid.UUID,
        data: ShippingAreaCreate,
        admin_id: uuid.UUID,
    ) -> ShippingAreaRead:
        zone = await self.repo.get_zone(zone_id)

        if zone is None:
            raise NotFoundError("Shipping zone", str(zone_id))

        if not zone.is_active:
            raise ConflictError("Inactive shipping zone", zone.name)

        existing = await self.repo.get_area_by_name(data.name)

        if existing:
            raise ConflictError("Shipping area", data.name)

        area = ShippingArea(
            zone_id=zone_id,
            name=data.name,
        )

        area = await self.repo.create_area(area)

        await self.audit_repo.create(
            {
                "admin_id": admin_id,
                "action": "CREATE",
                "resource_type": "SHIPPING_AREA",
                "resource_id": str(area.id),
                "description": (
                    f"Admin created shipping area {area.name} "
                    f"in zone {zone.name}"
                ),
                "new_values": {
                    "name": area.name,
                    "zone_id": str(area.zone_id),
                },
            }
        )

        return ShippingAreaRead.model_validate(area)

    async def get_areas(
        self,
        zone_id: uuid.UUID,
    ) -> list[ShippingAreaRead]:
        zone = await self.repo.get_zone(zone_id)

        if zone is None:
            raise NotFoundError("Shipping zone", str(zone_id))

        areas = await self.repo.get_areas_by_zone(zone_id)

        return [
            ShippingAreaRead.model_validate(area)
            for area in areas
        ]

    async def delete_area(
        self,
        area_id: uuid.UUID,
        admin_id: uuid.UUID,
    ) -> None:
        area = await self.repo.get_area(area_id)

        if area is None:
            raise NotFoundError("Shipping area", str(area_id))

        await self.audit_repo.create(
            {
                "admin_id": admin_id,
                "action": "DELETE",
                "resource_type": "SHIPPING_AREA",
                "resource_id": str(area.id),
                "description": f"Admin deleted shipping area {area.name}",
                "old_values": {
                    "name": area.name,
                    "zone_id": str(area.zone_id),
                },
            }
        )

        await self.repo.delete_area(area)

    # Rates
    async def create_rate(
        self,
        zone_id: uuid.UUID,
        data: ShippingRateCreate,
        admin_id: uuid.UUID,
    ) -> ShippingRateRead:
        zone = await self.repo.get_zone(zone_id)

        if zone is None:
            raise NotFoundError("Shipping zone", str(zone_id))

        existing = await self.repo.get_rate_by_zone(zone_id)

        if existing:
            raise ConflictError("Shipping rate", str(zone_id))

        rate = ShippingRate(
            zone_id=zone_id,
            **data.model_dump(),
        )

        rate = await self.repo.create_rate(rate)

        await self.audit_repo.create(
            {
                "admin_id": admin_id,
                "action": "CREATE",
                "resource_type": "SHIPPING_RATE",
                "resource_id": str(rate.id),
                "description": (
                    f"Admin created shipping rate for zone {zone.name}"
                ),
                "new_values": {
                    "zone_id": str(rate.zone_id),
                    "delivery_fee": str(rate.delivery_fee),
                    "free_shipping_threshold": (
                        str(rate.free_shipping_threshold)
                        if rate.free_shipping_threshold is not None
                        else None
                    ),
                },
            }
        )

        return ShippingRateRead.model_validate(rate)

    async def get_rate(
        self,
        zone_id: uuid.UUID,
    ) -> ShippingRateRead:
        rate = await self.repo.get_rate_by_zone(zone_id)

        if rate is None:
            raise NotFoundError("Shipping rate", str(zone_id))

        return ShippingRateRead.model_validate(rate)

    async def update_rate(
        self,
        zone_id: uuid.UUID,
        data: ShippingRateUpdate,
        admin_id: uuid.UUID,
    ) -> ShippingRateRead:
        rate = await self.repo.get_rate_by_zone(zone_id)

        if rate is None:
            raise NotFoundError("Shipping rate", str(zone_id))

        update_data = data.model_dump(exclude_unset=True)

        old_values = {
            field: self._serialize(getattr(rate, field))
            for field in update_data
        }

        for field, value in update_data.items():
            if value is None and field != "free_shipping_threshold":
                raise ValueError(f"{field} cannot be null")

            setattr(rate, field, value)

        rate = await self.repo.save_rate(rate)

        new_values = {
            field: self._serialize(getattr(rate, field))
            for field in update_data
        }

        await self.audit_repo.create(
            {
                "admin_id": admin_id,
                "action": "UPDATE",
                "resource_type": "SHIPPING_RATE",
                "resource_id": str(rate.id),
                "description": (
                    f"Admin updated shipping rate for zone {zone_id}"
                ),
                "old_values": old_values,
                "new_values": new_values,
            }
        )

        return ShippingRateRead.model_validate(rate)
