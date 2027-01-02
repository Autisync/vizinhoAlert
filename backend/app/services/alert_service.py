"""
Creating alerts and telling people about them, shared by the app API and the web
scan page so both follow the same anti-abuse rules.
"""
import asyncio
import logging
import secrets
import uuid
from datetime import timedelta
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utcnow
from app.core.config import settings
from app.core.i18n import alert_email
from app.core.security import hash_plate
from app.models.alert import Alert, AlertStatus, AlertType
from app.models.device import Device
from app.models.vehicle import Vehicle
from app.models.vehicle_member import VehicleMember
from app.services.email_service import send_email
from app.services.push_service import send_push_notification, send_status_update
from app.services.vehicle_access import can_access


log = logging.getLogger("vizinhoalert.alerts")

# Each confirmed false report costs the sender this much trust (start: 100).
TRUST_PENALTY_PER_REPORT = 25
# At or below this trust score a device is blocked from sending alerts for a while.
TRUST_BAN_THRESHOLD = 25
BAN_DAYS = 7


class AlertRefused(HTTPException):
    """An alert the rules don't allow; `code` lets the web page show its own wording."""

    def __init__(self, status_code: int, code: str, detail: str):
        super().__init__(status_code=status_code, detail=detail)
        self.code = code


async def find_vehicle(db: AsyncSession, qr_token: str) -> Optional[Vehicle]:
    return (
        await db.execute(
            select(Vehicle).where(Vehicle.qr_code_token == qr_token, Vehicle.is_active.is_(True))
        )
    ).scalar_one_or_none()


def check_not_banned(device: Device) -> None:
    if not device.is_banned:
        return
    if device.ban_expires_at is not None and device.ban_expires_at <= utcnow():
        device.is_banned = False
        device.ban_reason = None
        device.ban_expires_at = None
        return
    raise AlertRefused(status.HTTP_403_FORBIDDEN, "blocked", "This device can't send alerts right now")


async def create_alert(
    db: AsyncSession,
    sender: Device,
    vehicle: Vehicle,
    alert_type: AlertType,
    latitude: Optional[float],
    longitude: Optional[float],
    with_status_key: bool = False,
    via_plate: bool = False,
) -> Alert:
    """Apply the limits, store the alert and commit. The push goes out separately."""
    check_not_banned(sender)

    is_mine = await db.scalar(select(Vehicle.id).where(Vehicle.id == vehicle.id, can_access(sender.id)))
    if is_mine:
        raise AlertRefused(status.HTTP_400_BAD_REQUEST, "own_vehicle", "Cannot create alert for your own vehicle")

    now = utcnow()
    recent_same = await db.scalar(
        select(func.count(Alert.id)).where(
            Alert.sender_device_id == sender.id,
            Alert.vehicle_id == vehicle.id,
            Alert.created_at > now - timedelta(minutes=settings.ALERT_COOLDOWN_MINUTES),
            # A refusal after a plate alert would tell the sender the plate is registered.
            or_(via_plate, Alert.via_plate.is_(False)),
        )
    )
    if recent_same:
        raise AlertRefused(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "cooldown",
            f"You already alerted this vehicle. Try again in {settings.ALERT_COOLDOWN_MINUTES} minutes.",
        )

    hourly_cap = settings.RATE_LIMIT_ALERTS_PER_HOUR
    if sender.is_web:
        hourly_cap = max(1, hourly_cap // 2)  # anonymous browsers get half the allowance
    sent_last_hour = await db.scalar(
        select(func.count(Alert.id)).where(
            Alert.sender_device_id == sender.id,
            # Counting these would tell the sender which plates are registered.
            Alert.via_plate.is_(False),
            Alert.created_at > now - timedelta(hours=1),
        )
    )
    if not via_plate and (sent_last_hour or 0) >= hourly_cap:
        raise AlertRefused(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "hourly_limit",
            "You've sent a lot of alerts in the last hour. Try again later.",
        )

    alert = Alert(
        sender_device_id=sender.id,
        vehicle_id=vehicle.id,
        alert_type=alert_type,
        latitude=latitude,
        longitude=longitude,
        status_key=secrets.token_urlsafe(24) if with_status_key else None,
        via_plate=via_plate,
    )
    db.add(alert)
    await db.commit()
    await db.refresh(alert)
    return alert


async def notify_owner(session_maker, alert_id: uuid.UUID) -> None:
    """
    Push the new alert to everyone who drives the vehicle; if no push can be sent, email
    the ones who gave an address. Records how, or that, nobody could be reached.
    """
    try:
        async with session_maker() as db:
            alert = await db.get(Alert, alert_id)
            if alert is None:
                return
            vehicle = await db.get(Vehicle, alert.vehicle_id)
            if vehicle is None:
                return
            members = select(VehicleMember.device_id).where(VehicleMember.vehicle_id == vehicle.id)
            drivers = (
                await db.execute(select(Device).where(or_(Device.id == vehicle.device_id, Device.id.in_(members))))
            ).scalars().all()
            channel = None
            for driver in drivers:
                if await send_push_notification(db, driver, alert, vehicle.nickname):
                    channel = "push"
            if channel is None:
                for driver in drivers:
                    if driver.email and await send_email(
                        driver.email, *alert_email(driver.locale, alert.alert_type.value, vehicle.nickname)
                    ):
                        channel = "email"
            if channel:
                alert.notification_sent_at = utcnow()
                alert.notification_channel = channel
            else:
                alert.notification_failed_at = utcnow()
            await db.commit()
    except Exception:
        log.exception("owner push failed for alert %s", alert_id)


# How long a sender waits to learn whether the push went out. Slower than this and the
# answer is "pending"; the push still finishes and the sender's screen picks it up later.
NOTIFY_WAIT_SECONDS = 4.0
_running: set = set()  # keeps unfinished pushes from being garbage collected


def _run(coroutine) -> asyncio.Task:
    task = asyncio.create_task(coroutine)
    _running.add(task)
    task.add_done_callback(_running.discard)
    return task


async def _alert_plate(session_maker, sender_id: uuid.UUID, plate_hash: str, alert_type: AlertType) -> None:
    try:
        async with session_maker() as db:
            sender = await db.get(Device, sender_id)
            vehicles = (
                await db.execute(select(Vehicle).where(Vehicle.plate_hash == plate_hash, Vehicle.is_active.is_(True)))
            ).scalars().all()
            if sender is None:
                return
            sent = []
            for vehicle in vehicles:
                try:
                    alert = await create_alert(db, sender, vehicle, alert_type, None, None, via_plate=True)
                except AlertRefused:
                    continue
                sent.append(alert.id)
        for alert_id in sent:
            await notify_owner(session_maker, alert_id)
    except Exception:
        log.exception("plate alert failed")


def alert_plate(session_maker, sender: Device, plate: str, alert_type: AlertType) -> None:
    """
    Alert whoever registered this plate, without the sender learning if anyone did: the
    work happens apart from the request, so neither the answer nor its timing gives it
    away. No position goes along, since nothing proves the plate is the receiver's.
    """
    check_not_banned(sender)
    _run(_alert_plate(session_maker, sender.id, hash_plate(plate), alert_type))


async def notify_owner_and_wait(db: AsyncSession, session_maker, alert: Alert) -> None:
    """Push to the owner, then refresh `alert` so `alert.delivery` tells the sender the truth."""
    task = _run(notify_owner(session_maker, alert.id))
    await db.commit()  # hand the connection back to the pool while waiting
    await asyncio.wait({task}, timeout=NOTIFY_WAIT_SECONDS)
    await db.refresh(alert)


async def notify_sender(session_maker, alert_id: uuid.UUID) -> None:
    """Background task: tell an app sender that the owner answered (once per status)."""
    try:
        async with session_maker() as db:
            alert = await db.get(Alert, alert_id)
            if alert is None or alert.sender_notified_status == alert.status.value:
                return
            sender = await db.get(Device, alert.sender_device_id)
            if sender is None or sender.is_web or alert.via_plate:
                return
            await send_status_update(db, sender, alert)
            alert.sender_notified_status = alert.status.value
            await db.commit()
    except Exception:
        log.exception("sender push failed for alert %s", alert_id)


def apply_owner_action(alert: Alert, action: str) -> bool:
    """acknowledge / resolve. Returns True when the status changed."""
    now = utcnow()
    if action == "acknowledge" and alert.status == AlertStatus.ACTIVE:
        alert.status = AlertStatus.ACKNOWLEDGED
        alert.acknowledged_at = now
        return True
    if action == "resolve" and alert.status in (AlertStatus.ACTIVE, AlertStatus.ACKNOWLEDGED):
        alert.status = AlertStatus.RESOLVED
        alert.acknowledged_at = alert.acknowledged_at or now
        alert.resolved_at = now
        return True
    return False


async def report_alert(db: AsyncSession, alert: Alert, reason: str) -> None:
    """Flag a false or abusive alert and penalise its sender."""
    if alert.is_flagged:
        return
    now = utcnow()
    alert.is_flagged = True
    alert.flagged_at = now
    alert.flag_reason = reason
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
