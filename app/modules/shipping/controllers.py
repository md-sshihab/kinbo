
import uuid

from fastapi import APIRouter, Depends, Response, status

from app.modules.shipping.dependencies import ShippingServiceDep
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
from app.modules.users.dependencies import AdminDep, require_admin

router = APIRouter(prefix="/shipping", tags=["Shipping"])


# Zones
@router.post(
    "/zones",
    response_model=ShippingZoneRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
async def create_zone(
    data: ShippingZoneCreate,
    service: ShippingServiceDep,
    admin: AdminDep,
):
    return await service.create_zone(
        data=data,
        admin_id=admin.id,
    )


@router.get("/zones", response_model=list[ShippingZoneRead])
async def get_zones(service: ShippingServiceDep):
    zones = await service.get_zones()
    return [zone for zone in zones if zone.is_active]


@router.get("/zones/{zone_id}", response_model=ShippingZoneRead)
async def get_zone(
    zone_id: uuid.UUID,
    service: ShippingServiceDep,
):
    zone = await service.get_zone(zone_id)

    if not zone.is_active:
        from app.core.exceptions.errors import NotFoundError
        raise NotFoundError("Shipping zone", str(zone_id))

    return zone


@router.patch(
    "/zones/{zone_id}",
    response_model=ShippingZoneRead,
    dependencies=[Depends(require_admin)],
)
async def update_zone(
    zone_id: uuid.UUID,
    data: ShippingZoneUpdate,
    service: ShippingServiceDep,
    admin: AdminDep,
):
    return await service.update_zone(
        zone_id=zone_id,
        data=data,
        admin_id=admin.id,
    )


@router.delete(
    "/zones/{zone_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin)],
)
async def delete_zone(
    zone_id: uuid.UUID,
    service: ShippingServiceDep,
    admin: AdminDep,
):
    await service.delete_zone(
        zone_id=zone_id,
        admin_id=admin.id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Areas
@router.post(
    "/zones/{zone_id}/areas",
    response_model=ShippingAreaRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
async def create_area(
    zone_id: uuid.UUID,
    data: ShippingAreaCreate,
    service: ShippingServiceDep,
    admin: AdminDep,
):
    return await service.create_area(
        zone_id=zone_id,
        data=data,
        admin_id=admin.id,
    )


@router.get(
    "/zones/{zone_id}/areas",
    response_model=list[ShippingAreaRead],
)
async def get_areas(
    zone_id: uuid.UUID,
    service: ShippingServiceDep,
):
    return await service.get_areas(zone_id)


@router.delete(
    "/areas/{area_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin)],
)
async def delete_area(
    area_id: uuid.UUID,
    service: ShippingServiceDep,
    admin: AdminDep,
):
    await service.delete_area(
        area_id=area_id,
        admin_id=admin.id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Rates
@router.post(
    "/zones/{zone_id}/rate",
    response_model=ShippingRateRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
async def create_rate(
    zone_id: uuid.UUID,
    data: ShippingRateCreate,
    service: ShippingServiceDep,
    admin: AdminDep,
):
    return await service.create_rate(
        zone_id=zone_id,
        data=data,
        admin_id=admin.id,
    )


@router.get(
    "/zones/{zone_id}/rate",
    response_model=ShippingRateRead,
)
async def get_rate(
    zone_id: uuid.UUID,
    service: ShippingServiceDep,
):
    return await service.get_rate(zone_id)


@router.patch(
    "/zones/{zone_id}/rate",
    response_model=ShippingRateRead,
    dependencies=[Depends(require_admin)],
)
async def update_rate(
    zone_id: uuid.UUID,
    data: ShippingRateUpdate,
    service: ShippingServiceDep,
    admin: AdminDep,
):
    return await service.update_rate(
        zone_id=zone_id,
        data=data,
        admin_id=admin.id,
    )
