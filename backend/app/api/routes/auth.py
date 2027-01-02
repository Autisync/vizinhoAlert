import secrets
import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import (
    hash_device_id,
    generate_anonymous_token,
    create_access_token,
    hash_email_code,
    verify_token,
)
from app.core.rate_limiter import limiter
from app.models.device import Device
from app.core.clock import utcnow
from app.core.i18n import email_code_message, normalize_locale
from app.api.deps import get_active_device
from app.services import email_service
from app.schemas.device import (
    DeviceRegisterRequest,
    DeviceRegisterResponse,
    DeviceUpdateRequest,
    DeviceResponse,
    EmailRequest,
    EmailVerifyRequest,
)


router = APIRouter()


EMAIL_CODE_MINUTES = 15
EMAIL_CODE_ATTEMPTS = 10  # across codes, until a day passes without asking for one


def _device_response(device: Device) -> DeviceResponse:
    response = DeviceResponse.model_validate(device)
    response.email_available = email_service.email_enabled()
    return response


@router.post("/register", response_model=DeviceRegisterResponse)
@limiter.limit("20/minute")  # Rate limit per IP to prevent token farming
async def register_device(
    request: Request,
    data: DeviceRegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Register a new anonymous device or login existing one.
    No personal data required - only device ID.
    """
    device_hash = hash_device_id(data.device_id)
    
    # Check if device already exists
    result = await db.execute(
        select(Device).where(Device.device_id_hash == device_hash)
    )
    device = result.scalar_one_or_none()
    
    if device:
        # Update last seen
        device.last_seen_at = utcnow()
        if data.locale:
            device.locale = normalize_locale(data.locale)
    else:
        # Create new device - let SQLAlchemy default generate UUID
        device = Device(
            device_id_hash=device_hash,
            anonymous_token=generate_anonymous_token(),
            locale=normalize_locale(data.locale),
        )
        db.add(device)
    
    await db.commit()
    await db.refresh(device)
    
    # Generate JWT token (device.id is now a UUID object)
    access_token = create_access_token(device.id)
    
    return DeviceRegisterResponse(
        access_token=access_token,
        device_uuid=str(device.id),  # Convert UUID to string for response
    )


@router.get("/me", response_model=DeviceResponse)
async def get_current_device(
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
):
    """Get current device information"""
    result = await db.execute(
        select(Device).where(Device.id == device_id)
    )
    device = result.scalar_one_or_none()
    
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )
    
    return _device_response(device)


@router.patch("/me", response_model=DeviceResponse)
async def update_device(
    data: DeviceUpdateRequest,
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
):
    """Update device settings"""
    result = await db.execute(
        select(Device).where(Device.id == device_id)
    )
    device = result.scalar_one_or_none()
    
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )
    
    if data.locale:
        device.locale = normalize_locale(data.locale)

    if data.alert_radius_km is not None:
        device.alert_radius_km = data.alert_radius_km
    
    await db.commit()
    await db.refresh(device)
    
    return _device_response(device)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_device(
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete device and all associated data.
    GDPR: Right to erasure (Article 17).
    """
    result = await db.execute(
        select(Device).where(Device.id == device_id)
    )
    device = result.scalar_one_or_none()
    
    if device:
        await db.delete(device)
        await db.commit()


@router.put("/me/email", response_model=DeviceResponse)
@limiter.limit("3/minute;10/hour")
async def set_email(
    request: Request,
    data: EmailRequest,
    device: Device = Depends(get_active_device),
    db: AsyncSession = Depends(get_db),
):
    """Send a six-digit code to a backup address. Nothing else is sent there until it is verified."""
    if not email_service.email_enabled():
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Email isn't available")
    # Lock the row so parallel requests can't all pass the checks.
    await db.refresh(device, with_for_update=True)
    now = utcnow()
    if device.email_code_sent_at and device.email_code_sent_at < now - timedelta(days=1):
        device.email_code_attempts = 0
    if device.email_code_attempts >= EMAIL_CODE_ATTEMPTS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many wrong codes. Try again in a day"
        )
    if device.email_code_sent_at and device.email_code_sent_at > now - timedelta(minutes=1):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Wait a minute before asking for another code"
        )
    code = f"{secrets.randbelow(1_000_000):06d}"
    device.email_pending = data.email
    device.email_code_hash = hash_email_code(device.id, code)
    device.email_code_sent_at = now
    await db.commit()
    subject, body = email_code_message(device.locale, code, EMAIL_CODE_MINUTES)
    if not await email_service.send_email(data.email, subject, body):
        # Nobody received this code: forget it and let them try again straight away.
        device.email_pending = device.email_code_hash = None
        device.email_code_sent_at = now - timedelta(minutes=1)
        await db.commit()
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Couldn't send the email")
    await db.refresh(device)
    return _device_response(device)


@router.post("/me/email/verify", response_model=DeviceResponse)
@limiter.limit("10/minute")
async def verify_email(
    request: Request,
    data: EmailVerifyRequest,
    device: Device = Depends(get_active_device),
    db: AsyncSession = Depends(get_db),
):
    # Lock the row so parallel guesses can't share one attempt.
    await db.refresh(device, with_for_update=True)
    usable = (
        device.email_pending
        and device.email_code_hash
        and device.email_code_attempts < EMAIL_CODE_ATTEMPTS
        and device.email_code_sent_at > utcnow() - timedelta(minutes=EMAIL_CODE_MINUTES)
    )
    if usable:
        device.email_code_attempts += 1
    if not usable or not secrets.compare_digest(device.email_code_hash, hash_email_code(device.id, data.code)):
        await db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="The code is wrong or has expired")
    device.email = device.email_pending
    device.email_pending = device.email_code_hash = None
    device.email_code_attempts = 0
    await db.commit()
    await db.refresh(device)
    return _device_response(device)


@router.delete("/me/email", response_model=DeviceResponse)
async def remove_email(device: Device = Depends(get_active_device), db: AsyncSession = Depends(get_db)):
    device.email = device.email_pending = device.email_code_hash = None
    await db.commit()
    await db.refresh(device)
    return _device_response(device)
