from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import secrets
import uuid

from app.core.database import get_db
from app.core.security import generate_recovery_code, hash_recovery_code, hash_vehicle_id, verify_token
from app.core.rate_limiter import limiter
from app.api.deps import get_active_device
from app.core.plate_validation import normalize_plate
from app.models.device import Device
from sqlalchemy import func
from app.models.vehicle import Vehicle
from app.schemas.vehicle import (
    VehicleRegisterRequest,
    VehicleResponse,
    VehicleQRResponse,
    VehicleRecoverRequest,
    VehicleRecoveryCodeResponse,
    VehicleUpdateRequest,
)
from app.services.qr_service import generate_qr_code


router = APIRouter()

MAX_VEHICLES_PER_DEVICE = 5


async def _check_vehicle_cap(db: AsyncSession, device_id: uuid.UUID) -> None:
    # Lock the phone's row until commit, so two requests at once can't both pass the check.
    await db.execute(select(Device.id).where(Device.id == device_id).with_for_update())
    owned = await db.scalar(select(func.count(Vehicle.id)).where(Vehicle.device_id == device_id))
    if (owned or 0) >= MAX_VEHICLES_PER_DEVICE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"A phone can have up to {MAX_VEHICLES_PER_DEVICE} vehicles",
        )


@router.post("", response_model=VehicleResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")  # Rate limit for brute-force protection
async def register_vehicle(
    request: Request,
    data: VehicleRegisterRequest,
    owner: Device = Depends(get_active_device),
    db: AsyncSession = Depends(get_db),
):
    """
    Register a new vehicle.
    
    - License plate is validated against GB, IE, and EU formats
    - Plate is normalized (uppercase, no spaces/dashes)
    - Country is auto-detected from plate format
    - Vehicle ID is hashed - original plate is NEVER stored
    """
    # Plate is already normalized by Pydantic validator
    plate_norm = normalize_plate(data.vehicle_id)
    vehicle_hash = hash_vehicle_id(plate_norm)
    
    # Get country from auto-detected fields (populated by model_validator)
    country_code = data.detected_country_code
    country_name = data.detected_country_name
    
    # Check if vehicle already registered
    result = await db.execute(
        select(Vehicle).where(Vehicle.vehicle_id_hash == vehicle_hash)
    )
    existing = result.scalar_one_or_none()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This vehicle is already registered"
            + (" on this phone" if existing.device_id == owner.id else ""),
        )

    await _check_vehicle_cap(db, owner.id)
    
    # Create vehicle - device_id is already a UUID object
    vehicle = Vehicle(
        device_id=owner.id,
        vehicle_id_hash=vehicle_hash,
        qr_code_token=secrets.token_urlsafe(32),
        nickname=data.nickname,
        driver_note=(data.driver_note or "").strip() or None,
    )
    
    db.add(vehicle)
    await db.commit()
    await db.refresh(vehicle)
    
    # Return response with country detection
    return VehicleResponse(
        id=vehicle.id,
        qr_code_token=vehicle.qr_code_token,
        nickname=vehicle.nickname,
        driver_note=vehicle.driver_note,
        is_active=vehicle.is_active,
        created_at=vehicle.created_at,
        country_code=country_code,
        country_name=country_name,
    )


@router.post("/recover", response_model=VehicleResponse)
@limiter.limit("5/minute;20/hour")
async def recover_vehicle(
    request: Request,
    data: VehicleRecoverRequest,
    owner: Device = Depends(get_active_device),
    db: AsyncSession = Depends(get_db),
):
    """
    Move a vehicle to this phone with its plate and recovery code. The sticker, name,
    note and alerts come along; the old phone stops getting its alerts. The code stays
    valid, so a lost reply can simply be retried.
    """
    vehicle = (
        await db.execute(
            select(Vehicle).where(
                Vehicle.vehicle_id_hash == hash_vehicle_id(data.vehicle_id),
                Vehicle.recovery_code_hash == hash_recovery_code(data.recovery_code),
            )
        )
    ).scalar_one_or_none()
    if vehicle is None:
        # One answer for every mismatch, so this can't be used to look up plates.
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The plate and recovery code don't match",
        )
    if vehicle.device_id != owner.id:
        await _check_vehicle_cap(db, owner.id)
        vehicle.device_id = owner.id
        await db.commit()
        await db.refresh(vehicle)
    return vehicle


@router.post("/{vehicle_id}/recovery-code", response_model=VehicleRecoveryCodeResponse)
@limiter.limit("10/minute")
async def create_recovery_code(
    request: Request,
    vehicle_id: uuid.UUID,
    owner: Device = Depends(get_active_device),
    db: AsyncSession = Depends(get_db),
):
    """Make a new recovery code for one of this phone's vehicles. Replaces the old code."""
    vehicle = (
        await db.execute(select(Vehicle).where(Vehicle.id == vehicle_id, Vehicle.device_id == owner.id))
    ).scalar_one_or_none()
    if not vehicle:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found")
    code = generate_recovery_code()
    vehicle.recovery_code_hash = hash_recovery_code(code)
    await db.commit()
    return VehicleRecoveryCodeResponse(recovery_code=code)


@router.get("", response_model=list[VehicleResponse])
async def list_vehicles(
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
):
    """List all vehicles registered by this device"""
    result = await db.execute(
        select(Vehicle).where(
            Vehicle.device_id == device_id,
            Vehicle.is_active.is_(True)
        ).order_by(Vehicle.created_at)
    )
    vehicles = result.scalars().all()
    return vehicles


@router.get("/{vehicle_id}", response_model=VehicleResponse)
async def get_vehicle(
    vehicle_id: uuid.UUID,
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
):
    """Get vehicle details"""
    result = await db.execute(
        select(Vehicle).where(
            Vehicle.id == vehicle_id,
            Vehicle.device_id == device_id
        )
    )
    vehicle = result.scalar_one_or_none()
    
    if not vehicle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vehicle not found"
        )
    
    return vehicle


@router.patch("/{vehicle_id}", response_model=VehicleResponse)
async def update_vehicle(
    vehicle_id: uuid.UUID,
    data: VehicleUpdateRequest,
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
):
    """Rename a vehicle or set the note people see when they scan its sticker."""
    vehicle = (
        await db.execute(select(Vehicle).where(Vehicle.id == vehicle_id, Vehicle.device_id == device_id))
    ).scalar_one_or_none()
    if not vehicle:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found")
    fields = data.model_dump(exclude_unset=True)
    if "nickname" in fields:
        vehicle.nickname = fields["nickname"] or None
    if "driver_note" in fields:
        vehicle.driver_note = fields["driver_note"] or None
    await db.commit()
    await db.refresh(vehicle)
    return vehicle


@router.get("/{vehicle_id}/qr", response_model=VehicleQRResponse)
async def get_vehicle_qr_code(
    vehicle_id: uuid.UUID,
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
):
    """Generate QR code for vehicle"""
    result = await db.execute(
        select(Vehicle).where(
            Vehicle.id == vehicle_id,
            Vehicle.device_id == device_id
        )
    )
    vehicle = result.scalar_one_or_none()
    
    if not vehicle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vehicle not found"
        )
    
    qr_url, qr_data = generate_qr_code(vehicle.qr_code_token)
    
    return VehicleQRResponse(
        qr_code_url=qr_url,
        qr_code_data=qr_data,
        vehicle_id=str(vehicle.id),  # Convert UUID to string for response
    )


@router.delete("/{vehicle_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_vehicle(
    vehicle_id: uuid.UUID,
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
):
    """Delete a vehicle registration"""
    result = await db.execute(
        select(Vehicle).where(
            Vehicle.id == vehicle_id,
            Vehicle.device_id == device_id
        )
    )
    vehicle = result.scalar_one_or_none()
    
    if not vehicle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vehicle not found"
        )
    
    await db.delete(vehicle)
    await db.commit()
