from typing import Optional

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
import uuid

from app.api.deps import get_active_device
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.core.security import verify_token
from app.models.device import Device
from app.models.push_token import PushToken
from app.schemas.push import (
    PushTokenDeleteRequest,
    PushTokenRegisterRequest,
    PushTokenResponse,
    WebPushKeyResponse,
    WebPushRegisterRequest,
)
from app.services import web_push


router = APIRouter()


async def _save(
    db: AsyncSession, device_id: uuid.UUID, token: str, platform: str,
    p256dh: Optional[str] = None, auth: Optional[str] = None,
) -> PushToken:
    saved = (await db.execute(select(PushToken).where(PushToken.token == token))).scalar_one_or_none()
    if saved is None:
        # One token per device and platform: the new one replaces the old.
        await db.execute(
            update(PushToken)
            .where(PushToken.device_id == device_id, PushToken.platform == platform)
            .values(is_active=False)
        )
        saved = PushToken(token=token)
        db.add(saved)
    saved.device_id, saved.platform = device_id, platform
    saved.p256dh, saved.auth = p256dh, auth
    saved.is_active, saved.failure_count = True, 0
    await db.commit()
    await db.refresh(saved)
    return saved


@router.post("/token", response_model=PushTokenResponse, status_code=status.HTTP_201_CREATED)
async def register_push_token(
    data: PushTokenRegisterRequest,
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
):
    """Register or update push notification token"""
    return await _save(db, device_id, data.token, data.platform)


@router.get("/web-key", response_model=WebPushKeyResponse)
async def web_push_key():
    """The key a browser subscribes with."""
    return WebPushKeyResponse(public_key=web_push.public_key())


@router.post("/web", response_model=PushTokenResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("30/hour")
async def register_web_push(
    request: Request,
    data: WebPushRegisterRequest,
    device: Device = Depends(get_active_device),
    db: AsyncSession = Depends(get_db),
):
    """Notifications for an owner who uses the web app."""
    return await _save(db, device.id, data.endpoint, "web", data.keys.p256dh, data.keys.auth)


@router.delete("/token", status_code=status.HTTP_204_NO_CONTENT)
async def delete_push_token(
    data: PushTokenDeleteRequest,
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
):
    """Remove push notification token"""
    result = await db.execute(
        select(PushToken).where(
            PushToken.token == data.token,
            PushToken.device_id == device_id
        )
    )
    push_token = result.scalar_one_or_none()
    
    if push_token:
        await db.delete(push_token)
        await db.commit()
