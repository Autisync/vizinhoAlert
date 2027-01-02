import secrets
import uuid
from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_active_device
from app.core.clock import utcnow
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.core.security import generate_code, hash_code, hash_plate, verify_token
from app.models.device import Device
from app.models.sticker import Sticker
from app.models.vehicle import Vehicle
from app.models.vehicle_member import VehicleMember
from app.schemas.vehicle import (
    PlateRequest,
    RedeemRequest,
    RedeemResponse,
    VehicleCodeResponse,
    VehicleQRResponse,
    VehicleRegisterRequest,
    VehicleResponse,
    VehicleUpdateRequest,
)
from app.services.qr_service import generate_qr_code
from app.services.short_codes import new_short_code
from app.services.vehicle_access import can_access


router = APIRouter()

# Counts owned vehicles and vehicles shared with the phone together.
MAX_VEHICLES_PER_DEVICE = 5
MAX_MEMBERS_PER_VEHICLE = 5
SHARE_CODE_HOURS = 24


async def _check_vehicle_cap(db: AsyncSession, device_id: uuid.UUID) -> None:
    # Lock the phone's row until commit, so two requests at once can't both pass the check.
    await db.execute(select(Device.id).where(Device.id == device_id).with_for_update())
    count = await db.scalar(select(func.count(Vehicle.id)).where(can_access(device_id)))
    if (count or 0) >= MAX_VEHICLES_PER_DEVICE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"A phone can have up to {MAX_VEHICLES_PER_DEVICE} vehicles",
        )


async def _get_vehicle(
    db: AsyncSession, vehicle_id: uuid.UUID, device_id: uuid.UUID, owner_only: bool = False
) -> Vehicle:
    allowed = Vehicle.device_id == device_id if owner_only else can_access(device_id)
    vehicle = (await db.execute(select(Vehicle).where(Vehicle.id == vehicle_id, allowed))).scalar_one_or_none()
    if vehicle is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found")
    return vehicle


async def _member_count(db: AsyncSession, vehicle_id: uuid.UUID) -> int:
    return await db.scalar(
        select(func.count()).select_from(VehicleMember).where(VehicleMember.vehicle_id == vehicle_id)
    ) or 0


def _response(vehicle: Vehicle, device_id: uuid.UUID, members: int) -> VehicleResponse:
    response = VehicleResponse.model_validate(vehicle)
    if vehicle.device_id == device_id:
        response.shared_with = members
    else:
        response.role = "member"
        response.has_recovery_code = response.has_plate = False
    return response


async def _respond(db: AsyncSession, vehicle: Vehicle, device_id: uuid.UUID) -> VehicleResponse:
    return _response(vehicle, device_id, await _member_count(db, vehicle.id))


@router.post("", response_model=VehicleResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
async def register_vehicle(
    request: Request,
    data: VehicleRegisterRequest,
    owner: Device = Depends(get_active_device),
    db: AsyncSession = Depends(get_db),
):
    """Register a vehicle and give it a sticker to print at home. The plate is optional and added later."""
    await _check_vehicle_cap(db, owner.id)
    vehicle = Vehicle(
        device_id=owner.id,
        qr_code_token=secrets.token_urlsafe(32),
        short_code=await new_short_code(db),
        nickname=data.nickname or None,
        driver_note=data.driver_note or None,
    )
    db.add(vehicle)
    await db.commit()
    await db.refresh(vehicle)
    return _response(vehicle, owner.id, 0)


async def _recover(db: AsyncSession, device: Device, code_hash: str) -> Optional[Vehicle]:
    """Move a vehicle to this phone. The code stays valid, so a lost reply can be retried."""
    vehicle = (
        await db.execute(select(Vehicle).where(Vehicle.recovery_code_hash == code_hash).with_for_update())
    ).scalar_one_or_none()
    if vehicle is None or vehicle.device_id == device.id:
        return vehicle
    # A driver who already shares the vehicle becomes its owner; it mustn't count twice.
    await db.execute(
        delete(VehicleMember).where(VehicleMember.vehicle_id == vehicle.id, VehicleMember.device_id == device.id)
    )
    await _check_vehicle_cap(db, device.id)
    vehicle.device_id = device.id
    vehicle.share_code_hash = None  # made by the old phone
    return vehicle


async def _join(db: AsyncSession, device: Device, code_hash: str) -> Optional[Vehicle]:
    vehicle = (
        await db.execute(
            select(Vehicle)
            .where(Vehicle.share_code_hash == code_hash, Vehicle.share_code_expires_at > utcnow())
            .with_for_update()
        )
    ).scalar_one_or_none()
    if vehicle is None:
        return None
    if await db.scalar(select(Vehicle.id).where(Vehicle.id == vehicle.id, can_access(device.id))):
        return vehicle  # already in; leave the code for the person it was meant for
    await _check_vehicle_cap(db, device.id)
    if await _member_count(db, vehicle.id) >= MAX_MEMBERS_PER_VEHICLE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"A vehicle can be shared with up to {MAX_MEMBERS_PER_VEHICLE} phones",
        )
    db.add(VehicleMember(vehicle_id=vehicle.id, device_id=device.id))
    vehicle.share_code_hash = None
    return vehicle


async def _activate(db: AsyncSession, device: Device, code_hash: str) -> Optional[Vehicle]:
    """Claim a pre-printed sticker. Holding its slip is the proof that it is yours."""
    sticker = (
        await db.execute(select(Sticker).where(Sticker.activation_code_hash == code_hash).with_for_update())
    ).scalar_one_or_none()
    if sticker is None or sticker.cancelled_at is not None:
        return None
    if sticker.vehicle_id is not None:
        # Retrying after a lost reply is fine; anyone else gets the same answer as a wrong code.
        vehicle = await db.get(Vehicle, sticker.vehicle_id)
        return vehicle if vehicle is not None and vehicle.device_id == device.id else None
    await _check_vehicle_cap(db, device.id)
    vehicle = Vehicle(
        device_id=device.id,
        qr_code_token=sticker.qr_code_token,
        short_code=sticker.short_code,
        is_verified=True,
    )
    db.add(vehicle)
    await db.flush()
    sticker.vehicle_id = vehicle.id
    sticker.activated_at = utcnow()
    return vehicle


@router.post("/redeem", response_model=RedeemResponse)
@limiter.limit("5/minute;20/hour")
async def redeem_code(
    request: Request,
    data: RedeemRequest,
    device: Device = Depends(get_active_device),
    db: AsyncSession = Depends(get_db),
):
    """
    One box for every code: activates a pre-printed sticker, moves a vehicle to this
    phone (recovery code), or joins a vehicle another driver shared.
    """
    code_hash = hash_code(data.code)
    for kind, redeem in (("activated", _activate), ("recovered", _recover), ("joined", _join)):
        vehicle = await redeem(db, device, code_hash)
        if vehicle is not None:
            await db.commit()
            await db.refresh(vehicle)
            return RedeemResponse(kind=kind, vehicle=await _respond(db, vehicle, device.id))
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="That code isn't valid")


@router.post("/{vehicle_id}/recovery-code", response_model=VehicleCodeResponse)
@limiter.limit("10/minute")
async def create_recovery_code(
    request: Request,
    vehicle_id: uuid.UUID,
    owner: Device = Depends(get_active_device),
    db: AsyncSession = Depends(get_db),
):
    """Make a new recovery code for one of this phone's vehicles. Replaces the old code."""
    vehicle = await _get_vehicle(db, vehicle_id, owner.id, owner_only=True)
    code = generate_code()
    vehicle.recovery_code_hash = hash_code(code)
    await db.commit()
    return VehicleCodeResponse(code=code)


@router.post("/{vehicle_id}/share-code", response_model=VehicleCodeResponse)
@limiter.limit("10/minute")
async def create_share_code(
    request: Request,
    vehicle_id: uuid.UUID,
    owner: Device = Depends(get_active_device),
    db: AsyncSession = Depends(get_db),
):
    """A code that lets one other phone get this vehicle's alerts. Works once, for 24 hours."""
    vehicle = await _get_vehicle(db, vehicle_id, owner.id, owner_only=True)
    code = generate_code()
    vehicle.share_code_hash = hash_code(code)
    vehicle.share_code_expires_at = utcnow() + timedelta(hours=SHARE_CODE_HOURS)
    await db.commit()
    return VehicleCodeResponse(code=code, expires_at=vehicle.share_code_expires_at)


@router.put("/{vehicle_id}/plate", response_model=VehicleResponse)
@limiter.limit("10/hour")
async def set_plate(
    request: Request,
    vehicle_id: uuid.UUID,
    data: PlateRequest,
    owner: Device = Depends(get_active_device),
    db: AsyncSession = Depends(get_db),
):
    """
    Let people report this car by typing its plate. Nothing proves the plate is theirs, so
    it takes a verified sticker, and plate alerts never say where the car is.
    """
    vehicle = await _get_vehicle(db, vehicle_id, owner.id, owner_only=True)
    if not vehicle.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Only a car with a verified sticker can add a plate"
        )
    vehicle.plate_hash = hash_plate(data.plate)
    await db.commit()
    await db.refresh(vehicle)
    return await _respond(db, vehicle, owner.id)


@router.delete("/{vehicle_id}/plate", response_model=VehicleResponse)
async def remove_plate(
    vehicle_id: uuid.UUID,
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
):
    vehicle = await _get_vehicle(db, vehicle_id, device_id, owner_only=True)
    vehicle.plate_hash = None
    await db.commit()
    await db.refresh(vehicle)
    return await _respond(db, vehicle, device_id)


@router.delete("/{vehicle_id}/members", status_code=status.HTTP_204_NO_CONTENT)
async def stop_sharing(
    vehicle_id: uuid.UUID,
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
):
    """Owner: remove every other phone and cancel any unused share code."""
    vehicle = await _get_vehicle(db, vehicle_id, device_id, owner_only=True)
    await db.execute(delete(VehicleMember).where(VehicleMember.vehicle_id == vehicle.id))
    vehicle.share_code_hash = None
    await db.commit()


@router.get("", response_model=list[VehicleResponse])
async def list_vehicles(
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
):
    """Vehicles this phone owns or that were shared with it"""
    members = (
        select(func.count()).select_from(VehicleMember).where(VehicleMember.vehicle_id == Vehicle.id).scalar_subquery()
    )
    rows = await db.execute(
        select(Vehicle, members)
        .where(can_access(device_id), Vehicle.is_active.is_(True))
        .order_by(Vehicle.created_at)
    )
    return [_response(vehicle, device_id, count) for vehicle, count in rows.all()]


@router.get("/{vehicle_id}", response_model=VehicleResponse)
async def get_vehicle(
    vehicle_id: uuid.UUID,
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
):
    """Get vehicle details"""
    return await _respond(db, await _get_vehicle(db, vehicle_id, device_id), device_id)


@router.patch("/{vehicle_id}", response_model=VehicleResponse)
async def update_vehicle(
    vehicle_id: uuid.UUID,
    data: VehicleUpdateRequest,
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
):
    """
    Rename a vehicle or set the note people see when they scan its sticker. Any of its
    drivers can: whoever parked it knows when they'll be back.
    """
    vehicle = await _get_vehicle(db, vehicle_id, device_id)
    fields = data.model_dump(exclude_unset=True)
    if "nickname" in fields:
        vehicle.nickname = fields["nickname"] or None
    if "driver_note" in fields:
        vehicle.driver_note = fields["driver_note"] or None
    await db.commit()
    await db.refresh(vehicle)
    return await _respond(db, vehicle, device_id)


@router.get("/{vehicle_id}/qr", response_model=VehicleQRResponse)
async def get_vehicle_qr_code(
    vehicle_id: uuid.UUID,
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
):
    """Generate QR code for vehicle"""
    vehicle = await _get_vehicle(db, vehicle_id, device_id)
    if vehicle.short_code is None:  # registered before stickers had one
        vehicle.short_code = await new_short_code(db)
        await db.commit()
    qr_url, qr_data = generate_qr_code(vehicle.qr_code_token, vehicle.short_code)
    return VehicleQRResponse(qr_code_url=qr_url, qr_code_data=qr_data, vehicle_id=str(vehicle.id))


@router.delete("/{vehicle_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_vehicle(
    vehicle_id: uuid.UUID,
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
):
    """Owner: delete the vehicle. Another driver: leave it, and the vehicle stays."""
    vehicle = await _get_vehicle(db, vehicle_id, device_id)
    if vehicle.device_id == device_id:
        await db.delete(vehicle)
    else:
        await db.execute(
            delete(VehicleMember).where(
                VehicleMember.vehicle_id == vehicle.id, VehicleMember.device_id == device_id
            )
        )
    await db.commit()
