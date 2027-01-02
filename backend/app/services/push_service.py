import logging
import uuid
from typing import List

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utcnow
from app.core.config import settings
from app.core.i18n import alert_message, status_update
from app.models.alert import Alert
from app.models.device import Device
from app.models.push_token import PushToken
from app.services import web_push


log = logging.getLogger("vizinhoalert.push")

EXPO_PUSH_URL = "https://exp.host/--/api/v2/push/send"
# Android notification channel created by the app (lib/pushNotifications.ts).
ANDROID_CHANNEL_ID = "alerts"
# A token that keeps failing is switched off so we stop sending to it.
MAX_TOKEN_FAILURES = 5

# Swapped out in tests.
http_client_factory = httpx.AsyncClient


def build_messages(tokens: List[PushToken], title: str, body: str, data: dict) -> List[dict]:
    return [
        {
            "to": token.token,
            "title": title,
            "body": body,
            "data": data,
            "sound": "default",
            "priority": "high",
            "channelId": ANDROID_CHANNEL_ID,
        }
        for token in tokens
    ]


def apply_tickets(tokens: List[PushToken], tickets: List[dict]) -> int:
    """
    Record Expo's per-message answer on each token. Returns how many were accepted.
    Expo answers 200 even when individual messages fail, so each ticket is checked.
    """
    accepted = 0
    now = utcnow()
    for token, ticket in zip(tokens, tickets):
        if ticket.get("status") == "ok":
            accepted += 1
            token.last_success_at = now
            token.failure_count = 0
            continue
        error = (ticket.get("details") or {}).get("error")
        token.failure_count = (token.failure_count or 0) + 1
        if error == "DeviceNotRegistered" or token.failure_count >= MAX_TOKEN_FAILURES:
            # The app was uninstalled or the token is dead: stop sending to it.
            token.is_active = False
        log.info("push ticket error=%s message=%s", error, ticket.get("message"))
    return accepted


async def _send_expo(client, tokens: List[PushToken], title: str, body: str, data: dict) -> int:
    headers = {"Accept": "application/json", "Content-Type": "application/json"}
    if settings.EXPO_ACCESS_TOKEN:
        headers["Authorization"] = f"Bearer {settings.EXPO_ACCESS_TOKEN}"
    response = await client.post(EXPO_PUSH_URL, json=build_messages(tokens, title, body, data), headers=headers)
    if response.status_code != 200:
        log.warning("push send rejected: HTTP %s %s", response.status_code, response.text[:200])
        return 0
    tickets = (response.json() or {}).get("data") or []
    if isinstance(tickets, dict):  # a single message gets a single ticket object
        tickets = [tickets]
    return apply_tickets(tokens, tickets)


async def _send_web(client, token: PushToken, title: str, body: str, data: dict) -> int:
    content, headers = web_push.build_request(
        token.token, token.p256dh, token.auth, {"title": title, "body": body, "data": data}
    )
    response = await client.post(token.token, content=content, headers=headers)
    if response.status_code in (200, 201, 202, 204):
        ticket = {"status": "ok"}
    else:
        # 404 and 410: the owner turned notifications off or cleared the browser.
        gone = response.status_code in (404, 410)
        ticket = {
            "status": "error",
            "message": f"HTTP {response.status_code} {response.text[:200]}",
            "details": {"error": "DeviceNotRegistered"} if gone else {},
        }
    return apply_tickets([token], [ticket])


async def send_to_device(db: AsyncSession, device_id: uuid.UUID, title: str, body: str, data: dict) -> bool:
    """Push one message to every active token of a device. True if a push service accepted any."""
    tokens = (await db.execute(
        select(PushToken).where(PushToken.device_id == device_id, PushToken.is_active.is_(True))
    )).scalars().all()
    phones = [t for t in tokens if t.platform != "web"]
    sends = [(_send_web, t) for t in tokens if t.platform == "web"]
    if phones:
        sends.append((_send_expo, phones))

    accepted = 0
    for send, target in sends:  # one service failing must not stop the others
        try:
            async with http_client_factory(timeout=10.0) as client:
                accepted += await send(client, target, title, body, data)
        except httpx.HTTPError as exc:
            log.warning("push send failed: %s", type(exc).__name__)
    return accepted > 0


async def send_push_notification(
    db: AsyncSession,
    owner: Device,
    alert: Alert,
    vehicle_nickname: str | None = None,
) -> bool:
    """Tell one of the vehicle's drivers about a new alert, in their language."""
    locale = owner.locale
    title = f"VizinhoAlert · {vehicle_nickname}" if vehicle_nickname else "VizinhoAlert"
    body = alert_message(locale, alert.alert_type.value)
    data = {"kind": "alert", "alert_id": str(alert.id), "alert_type": alert.alert_type.value}
    return await send_to_device(db, owner.id, title, body, data)


async def send_status_update(db: AsyncSession, sender: Device, alert: Alert) -> bool:
    """Tell an app sender that the owner acknowledged or resolved their alert."""
    status = alert.status.value
    title, body = status_update(sender.locale, status)
    if not body:
        return False
    data = {"kind": "status", "alert_id": str(alert.id), "status": status}
    return await send_to_device(db, sender.id, title, body, data)
