"""
Data retention (GDPR data minimisation). Runs inside the API on a timer
(CLEANUP_INTERVAL_MINUTES), so no cron job is needed.

- Alerts: deleted when they expire (30 days).
- Devices without vehicles: deleted 90 days after they were last seen.
- Devices that own a vehicle: kept while the sticker is in use, deleted after
  365 days without the app being opened (the app checks in on every launch).
"""
import asyncio
import logging
from datetime import timedelta

from sqlalchemy import delete, exists, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utcnow
from app.models.alert import Alert
from app.models.device import Device
from app.models.vehicle import Vehicle
from app.models.vehicle_member import VehicleMember


log = logging.getLogger("vizinhoalert.cleanup")

DEVICE_RETENTION_DAYS = 90
OWNER_DEVICE_RETENTION_DAYS = 365


async def cleanup_expired_alerts(db: AsyncSession) -> int:
    result = await db.execute(delete(Alert).where(Alert.expires_at < utcnow()))
    await db.commit()
    return result.rowcount or 0


async def cleanup_inactive_devices(db: AsyncSession) -> int:
    now = utcnow()
    # Includes phones a vehicle was shared with: they still need its alerts.
    owns_vehicle = or_(
        exists(select(Vehicle.id).where(Vehicle.device_id == Device.id)),
        exists(select(VehicleMember.device_id).where(VehicleMember.device_id == Device.id)),
    )
    result = await db.execute(
        delete(Device).where(
            ((~owns_vehicle) & (Device.last_seen_at < now - timedelta(days=DEVICE_RETENTION_DAYS)))
            | (owns_vehicle & (Device.last_seen_at < now - timedelta(days=OWNER_DEVICE_RETENTION_DAYS)))
        )
    )
    await db.commit()
    return result.rowcount or 0


async def cleanup_housekeeping_tables(db: AsyncSession) -> None:
    """abuse_metrics and rate_limits exist only in the SQL schema; skip them if absent."""
    for table in ("abuse_metrics", "rate_limits"):
        exists_row = await db.scalar(text("SELECT to_regclass(:t)"), {"t": table})
        if exists_row:
            await db.execute(text(f"DELETE FROM {table} WHERE expires_at < now()"))
    await db.commit()


async def run_cleanup_once(session_maker) -> dict:
    async with session_maker() as db:
        alerts = await cleanup_expired_alerts(db)
        devices = await cleanup_inactive_devices(db)
        await cleanup_housekeeping_tables(db)
    if alerts or devices:
        log.info("cleanup: %s expired alerts, %s inactive devices deleted", alerts, devices)
    return {"alerts": alerts, "devices": devices}


async def cleanup_loop(session_maker, interval_minutes: int) -> None:
    await asyncio.sleep(30)  # let the app finish starting
    while True:
        try:
            await run_cleanup_once(session_maker)
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("cleanup run failed")
        await asyncio.sleep(max(1, interval_minutes) * 60)
