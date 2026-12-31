import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_active_device
from app.core.clock import utcnow
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.core.security import verify_token
from app.models.alert import Alert, AlertStatus
from app.models.device import Device
from app.models.vehicle import Vehicle
from app.schemas.alert import (
    AlertCreateRequest,
    AlertListResponse,
    AlertReportRequest,
    AlertResponse,
)
from app.services.push_service import send_push_notification


router = APIRouter()

# Each confirmed false report costs the sender this much trust (start: 100).
TRUST_PENALTY_PER_REPORT = 25
# At or below this trust score a device is blocked from sending alerts for a while.
TRUST_BAN_THRESHOLD = 25
BAN_DAYS = 7


@router.post("", response_model=AlertResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("30/minute")
async def create_alert(
    request: Request,
    data: AlertCreateRequest,
    sender: Device = Depends(get_active_device),
    db: AsyncSession = Depends(get_db),
):
    """
    Alert a vehicle's owner after scanning its QR sticker.
    Only predefined alert types: no free text, so the channel can't be used for abuse.
    """
    vehicle = (
        await db.execute(
            select(Vehicle).where(Vehicle.qr_code_token == data.vehicle_qr_token, Vehicle.is_active.is_(True))
        )
    ).scalar_one_or_none()
    if not vehicle:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found")

    if vehicle.device_id == sender.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot create alert for your own vehicle")

    now = utcnow()

    # One sender, one vehicle: one alert per cooldown window (stops repeat taps and harassment).
    recent_same = await db.scalar(
        select(func.count(Alert.id)).where(
            Alert.sender_device_id == sender.id,
            Alert.vehicle_id == vehicle.id,
            Alert.created_at > now - timedelta(minutes=settings.ALERT_COOLDOWN_MINUTES),
        )
    )
    if recent_same:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"You already alerted this vehicle. Try again in {settings.ALERT_COOLDOWN_MINUTES} minutes.",
        )

    sent_last_hour = await db.scalar(
        select(func.count(Alert.id)).where(
            Alert.sender_device_id == sender.id,
            Alert.created_at > now - timedelta(hours=1),
        )
    )
    if (sent_last_hour or 0) >= settings.RATE_LIMIT_ALERTS_PER_HOUR:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="You've sent a lot of alerts in the last hour. Try again later.",
        )

    alert = Alert(
        sender_device_id=sender.id,
        vehicle_id=vehicle.id,
        alert_type=data.alert_type,
        latitude=data.latitude,
        longitude=data.longitude,
    )
    db.add(alert)
    await db.commit()
    await db.refresh(alert)

    await send_push_notification(db, vehicle.device_id, alert, vehicle.nickname)
    await db.commit()
    await db.refresh(alert)
    return alert


def _my_alerts_filter(device_id: uuid.UUID):
    now = utcnow()
    my_vehicles = select(Vehicle.id).where(Vehicle.device_id == device_id)
    return and_(Alert.vehicle_id.in_(my_vehicles), Alert.expires_at > now)


@router.get("", response_model=AlertListResponse)
async def list_my_alerts(
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    """Alerts about this device's vehicles, newest first. Expired alerts are left out."""
    where = _my_alerts_filter(device_id)
    alerts = list(
        (
            await db.execute(
                select(Alert).where(where).order_by(Alert.created_at.desc()).offset(offset).limit(limit + 1)
            )
        ).scalars().all()
    )
    has_more = len(alerts) > limit
    total = await db.scalar(select(func.count(Alert.id)).where(where))
    return AlertListResponse(alerts=alerts[:limit], total=total or 0, has_more=has_more)


async def _get_my_alert(db: AsyncSession, alert_id: uuid.UUID, device_id: uuid.UUID) -> Alert:
    alert = (
        await db.execute(select(Alert).where(Alert.id == alert_id, _my_alerts_filter(device_id)))
    ).scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found")
    return alert


@router.get("/{alert_id}", response_model=AlertResponse)
async def get_alert(
    alert_id: uuid.UUID,
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
):
    return await _get_my_alert(db, alert_id, device_id)


@router.post("/{alert_id}/acknowledge", response_model=AlertResponse)
async def acknowledge_alert(
    alert_id: uuid.UUID,
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
):
    """Owner has seen the alert ("On my way")."""
    alert = await _get_my_alert(db, alert_id, device_id)
    if alert.status == AlertStatus.ACTIVE:
        alert.status = AlertStatus.ACKNOWLEDGED
        alert.acknowledged_at = utcnow()
        await db.commit()
        await db.refresh(alert)
    return alert


@router.post("/{alert_id}/resolve", response_model=AlertResponse)
async def resolve_alert(
    alert_id: uuid.UUID,
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
):
    """Owner has dealt with it ("Sorted")."""
    alert = await _get_my_alert(db, alert_id, device_id)
    if alert.status in (AlertStatus.ACTIVE, AlertStatus.ACKNOWLEDGED):
        now = utcnow()
        alert.status = AlertStatus.RESOLVED
        alert.acknowledged_at = alert.acknowledged_at or now
        alert.resolved_at = now
        await db.commit()
        await db.refresh(alert)
    return alert


@router.post("/{alert_id}/report", response_model=AlertResponse)
async def report_alert(
    alert_id: uuid.UUID,
    data: AlertReportRequest,
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
):
    """
    Owner reports a false or abusive alert. The sender loses trust; a sender whose
    alerts keep being reported is blocked from sending for a week.
    """
    alert = await _get_my_alert(db, alert_id, device_id)
    if alert.is_flagged:
        return alert

    now = utcnow()
    alert.is_flagged = True
    alert.flagged_at = now
    alert.flag_reason = data.reason.value
    alert.status = AlertStatus.FLAGGED

    vehicle = await db.get(Vehicle, alert.vehicle_id)
    if vehicle is not None:
        vehicle.false_alert_count = (vehicle.false_alert_count or 0) + 1

    sender = await db.get(Device, alert.sender_device_id)
    if sender is not None:
        sender.trust_score = max(0, (sender.trust_score or 100) - TRUST_PENALTY_PER_REPORT)
        if sender.trust_score <= TRUST_BAN_THRESHOLD and not sender.is_banned:
            sender.is_banned = True
            sender.ban_reason = "reported_alerts"
            sender.ban_expires_at = now + timedelta(days=BAN_DAYS)

    await db.commit()
    await db.refresh(alert)
    return alert
