import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, status
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_active_device
from app.core.clock import utcnow
from app.core.database import async_session_maker, get_db
from app.core.rate_limiter import limiter
from app.core.security import verify_token
from app.models.alert import Alert, AlertType
from app.models.device import Device
from app.models.vehicle import Vehicle
from app.schemas.alert import (
    AlertCreateRequest,
    AlertListResponse,
    AlertReportRequest,
    AlertResponse,
    FindCodeRequest,
    FindCodeResponse,
    SentAlertListResponse,
)
from app.schemas.vehicle import PlateRequest
from app.services import alert_service
from app.services.short_codes import find_token
from app.services.vehicle_access import can_access


router = APIRouter()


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
    `delivery` in the answer says whether a push could be sent to the owner.
    """
    vehicle = await alert_service.find_vehicle(db, data.vehicle_qr_token)
    if not vehicle:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found")
    alert = await alert_service.create_alert(
        db, sender, vehicle, data.alert_type, data.latitude, data.longitude
    )
    await alert_service.notify_owner_and_wait(db, async_session_maker, alert)
    return alert


@router.post("/find-code", response_model=FindCodeResponse)
@limiter.limit("10/minute;60/hour")
async def find_code(
    request: Request,
    data: FindCodeRequest,
    sender: Device = Depends(get_active_device),
    db: AsyncSession = Depends(get_db),
):
    """The sticker behind a short code, for someone who can't scan it."""
    token = await find_token(db, data.code)
    if token is None or await alert_service.find_vehicle(db, token) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No car has that code")
    return FindCodeResponse(qr_code_token=token)


class PlateAlertRequest(PlateRequest):
    alert_type: AlertType


@router.post("/by-plate", status_code=status.HTTP_202_ACCEPTED)
@limiter.limit("10/hour;30/day")
async def alert_by_plate(
    request: Request,
    data: PlateAlertRequest,
    sender: Device = Depends(get_active_device),
):
    """Always the same answer, whether or not the plate is registered."""
    alert_service.alert_plate(async_session_maker, sender, data.plate, data.alert_type)
    return {"status": "received"}


def _my_alerts_filter(device_id: uuid.UUID):
    my_vehicles = select(Vehicle.id).where(can_access(device_id))
    return and_(Alert.vehicle_id.in_(my_vehicles), Alert.expires_at > utcnow())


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


@router.get("/sent", response_model=SentAlertListResponse)
async def list_sent_alerts(
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
    limit: int = Query(20, ge=1, le=50),
):
    """Alerts this device sent, with the owner's answer. Shows nothing about the owner."""
    rows = (
        await db.execute(
            select(Alert, Vehicle.nickname)
            .join(Vehicle, Vehicle.id == Alert.vehicle_id)
            .where(Alert.sender_device_id == device_id, Alert.via_plate.is_(False), Alert.expires_at > utcnow())
            .order_by(Alert.created_at.desc())
            .limit(limit)
        )
    ).all()
    return SentAlertListResponse(
        alerts=[
            {
                "id": a.id,
                "alert_type": a.alert_type,
                "status": a.status,
                "created_at": a.created_at,
                "acknowledged_at": a.acknowledged_at,
                "resolved_at": a.resolved_at,
                "vehicle_nickname": nickname,
                "delivery": a.delivery,
            }
            for a, nickname in rows
        ]
    )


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


async def _owner_action(action: str, alert_id, device_id, db, background: BackgroundTasks) -> Alert:
    alert = await _get_my_alert(db, alert_id, device_id)
    if alert_service.apply_owner_action(alert, action):
        await db.commit()
        await db.refresh(alert)
        background.add_task(alert_service.notify_sender, async_session_maker, alert.id)
    return alert


@router.post("/{alert_id}/acknowledge", response_model=AlertResponse)
async def acknowledge_alert(
    alert_id: uuid.UUID,
    background: BackgroundTasks,
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
):
    """Owner has seen the alert ("On my way"). The sender is told."""
    return await _owner_action("acknowledge", alert_id, device_id, db, background)


@router.post("/{alert_id}/resolve", response_model=AlertResponse)
async def resolve_alert(
    alert_id: uuid.UUID,
    background: BackgroundTasks,
    device_id: uuid.UUID = Depends(verify_token),
    db: AsyncSession = Depends(get_db),
):
    """Owner has dealt with it ("Sorted"). The sender is told."""
    return await _owner_action("resolve", alert_id, device_id, db, background)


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
    await alert_service.report_alert(db, alert, data.reason.value)
    await db.commit()
    await db.refresh(alert)
    return alert
