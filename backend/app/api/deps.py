import uuid

from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utcnow
from app.core.database import get_db
from app.core.security import verify_token
from app.models.device import Device


async def get_active_device(
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
) -> Device:
    """
    The calling device, loaded from the database. A token for a deleted device is
    refused (the JWT outlives the data after "delete my data"), and so is a banned one.
    """
    device = (await db.execute(select(Device).where(Device.id == device_id))).scalar_one_or_none()
    if device is None or not device.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Device not registered",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if device.is_banned:
        if device.ban_expires_at is not None and device.ban_expires_at <= utcnow():
            device.is_banned = False
            device.ban_reason = None
            device.ban_expires_at = None
        else:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This device can't send alerts right now")
    return device
