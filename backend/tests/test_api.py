import os
import uuid
from datetime import timedelta

import httpx
import pytest
from sqlalchemy import text, update

pytestmark = pytest.mark.skipif(not os.environ.get("TEST_DATABASE_URL"), reason="TEST_DATABASE_URL not set")

if os.environ.get("TEST_DATABASE_URL"):
    from app.core.clock import utcnow
    from app.core.database import async_session_maker, engine, init_db
    from app.core.rate_limiter import limiter
    from app.main import app
    from app.models.alert import Alert
    from app.models.device import Device
    from app.services import push_service
    from app.services.cleanup_service import run_cleanup_once

    limiter.enabled = False


@pytest.fixture(scope="session", autouse=True)
async def schema():
    async with engine.begin() as conn:
        await conn.execute(text("DROP SCHEMA public CASCADE"))
        await conn.execute(text("CREATE SCHEMA public"))
    await init_db()   # builds the schema from migrations/001_initial_schema.sql
    await init_db()   # and is a no-op the second time
    yield
    await engine.dispose()


@pytest.fixture
async def client():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test/api/v1") as c:
        yield c


class FakeExpo:
    """Stands in for httpx.AsyncClient inside push_service and records what was sent."""
    sent: list = []
    tickets: list = []

    def __init__(self, *a, **kw):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def post(self, url, json=None, headers=None):
        FakeExpo.sent.append(json)
        tickets = FakeExpo.tickets or [{"status": "ok", "id": "t"} for _ in json]
        return httpx.Response(200, json={"data": tickets})


@pytest.fixture(autouse=True)
def fake_expo(monkeypatch):
    FakeExpo.sent = []
    FakeExpo.tickets = []
    monkeypatch.setattr(push_service, "http_client_factory", FakeExpo)
    return FakeExpo


async def register(client) -> dict:
    r = await client.post("/auth/register", json={"device_id": uuid.uuid4().hex})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def random_plate() -> str:
    import random
    import string
    letters = string.ascii_uppercase.replace("I", "").replace("Q", "")
    return "".join(random.choices(letters, k=2)) + f"{random.randint(10, 99)}" + "".join(random.choices(letters, k=3))


async def owner_with_vehicle(client, nickname="Blue Clio"):
    owner = await register(client)
    r = await client.post("/vehicles", json={"vehicle_id": random_plate(), "nickname": nickname}, headers=owner)
    assert r.status_code == 201, r.text
    return owner, r.json()


async def send_alert(client, headers, token, alert_type="LIGHTS_ON"):
    return await client.post(
        "/alerts",
        json={"vehicle_qr_token": token, "alert_type": alert_type, "latitude": 38.72, "longitude": -9.14},
        headers=headers,
    )


async def test_health(client):
    r = await client.get("/health")
    assert r.json()["status"] == "healthy"
    assert (await client.get("/health/db")).json()["database"] == "connected"


async def test_alert_round_trip_with_push(client, fake_expo):
    owner, vehicle = await owner_with_vehicle(client)
    await client.post("/push/token", json={"token": "ExponentPushToken[abc123def456]", "platform": "android"}, headers=owner)
    neighbour = await register(client)

    r = await send_alert(client, neighbour, vehicle["qr_code_token"])
    assert r.status_code == 201, r.text           # the enum value is stored as "lights_on"
    alert = r.json()
    assert alert["alert_type"] == "lights_on"
    assert alert["status"] == "active"
    assert alert["notification_sent_at"] is not None

    message = fake_expo.sent[0][0]
    assert message["to"] == "ExponentPushToken[abc123def456]"
    assert message["channelId"] == "alerts"
    assert "Blue Clio" in message["title"]

    listing = (await client.get("/alerts", headers=owner)).json()
    assert listing["total"] == 1 and listing["alerts"][0]["id"] == alert["id"]

    # the sender can't read the owner's alerts
    assert (await client.get(f"/alerts/{alert['id']}", headers=neighbour)).status_code == 404

    acked = (await client.post(f"/alerts/{alert['id']}/acknowledge", headers=owner)).json()
    assert acked["status"] == "acknowledged" and acked["acknowledged_at"]
    resolved = (await client.post(f"/alerts/{alert['id']}/resolve", headers=owner)).json()
    assert resolved["status"] == "resolved" and resolved["resolved_at"]


async def test_cannot_alert_own_vehicle(client):
    owner, vehicle = await owner_with_vehicle(client)
    assert (await send_alert(client, owner, vehicle["qr_code_token"])).status_code == 400


async def test_cooldown_per_vehicle(client):
    _, vehicle = await owner_with_vehicle(client)
    neighbour = await register(client)
    assert (await send_alert(client, neighbour, vehicle["qr_code_token"])).status_code == 201
    second = await send_alert(client, neighbour, vehicle["qr_code_token"], "window_open")
    assert second.status_code == 429


async def test_hourly_limit_per_sender(client):
    from app.core.config import settings
    neighbour = await register(client)
    for _ in range(settings.RATE_LIMIT_ALERTS_PER_HOUR):
        _, vehicle = await owner_with_vehicle(client)
        assert (await send_alert(client, neighbour, vehicle["qr_code_token"])).status_code == 201
    _, vehicle = await owner_with_vehicle(client)
    assert (await send_alert(client, neighbour, vehicle["qr_code_token"])).status_code == 429


async def test_reports_ban_the_sender(client):
    sender = await register(client)
    last = None
    for _ in range(3):
        owner, vehicle = await owner_with_vehicle(client)
        alert = (await send_alert(client, sender, vehicle["qr_code_token"])).json()
        r = await client.post(f"/alerts/{alert['id']}/report", json={"reason": "harassment"}, headers=owner)
        assert r.json()["is_flagged"] is True and r.json()["status"] == "flagged"
        last = vehicle
    # trust 100 -> 25 after three reports: blocked
    _, vehicle = await owner_with_vehicle(client)
    assert (await send_alert(client, sender, vehicle["qr_code_token"])).status_code == 403
    assert last is not None


async def test_expired_ban_is_lifted(client):
    sender = await register(client)
    me = (await client.get("/auth/me", headers=sender)).json()
    async with async_session_maker() as db:
        await db.execute(
            update(Device)
            .where(Device.id == uuid.UUID(me["id"]))
            .values(is_banned=True, ban_expires_at=utcnow() - timedelta(minutes=1))
        )
        await db.commit()
    _, vehicle = await owner_with_vehicle(client)
    assert (await send_alert(client, sender, vehicle["qr_code_token"])).status_code == 201


async def test_dead_push_token_is_switched_off(client, fake_expo):
    owner, vehicle = await owner_with_vehicle(client)
    await client.post("/push/token", json={"token": "ExponentPushToken[deadtoken0001]", "platform": "ios"}, headers=owner)
    fake_expo.tickets = [{"status": "error", "message": "gone", "details": {"error": "DeviceNotRegistered"}}]
    neighbour = await register(client)
    alert = (await send_alert(client, neighbour, vehicle["qr_code_token"])).json()
    assert alert["notification_sent_at"] is None

    fake_expo.sent = []
    neighbour2 = await register(client)
    await send_alert(client, neighbour2, vehicle["qr_code_token"])
    assert fake_expo.sent == []   # token deactivated, nothing sent the second time


async def test_push_token_rejects_non_expo_values(client):
    owner = await register(client)
    r = await client.post("/push/token", json={"token": "not-a-push-token", "platform": "ios"}, headers=owner)
    assert r.status_code == 422


async def test_duplicate_plate_and_vehicle_cap(client):
    owner = await register(client)
    plate = random_plate()
    assert (await client.post("/vehicles", json={"vehicle_id": plate}, headers=owner)).status_code == 201
    dup = await client.post("/vehicles", json={"vehicle_id": plate.lower()}, headers=owner)
    assert dup.status_code == 409
    for _ in range(4):
        assert (await client.post("/vehicles", json={"vehicle_id": random_plate()}, headers=owner)).status_code == 201
    assert (await client.post("/vehicles", json={"vehicle_id": random_plate()}, headers=owner)).status_code == 400


async def test_invalid_plate_is_rejected(client):
    owner = await register(client)
    r = await client.post("/vehicles", json={"vehicle_id": "INVALID"}, headers=owner)
    assert r.status_code == 422
    assert "Invalid license plate format" in r.text


async def test_delete_my_data_revokes_token(client):
    owner, vehicle = await owner_with_vehicle(client)
    assert (await client.delete("/auth/me", headers=owner)).status_code == 204
    # the JWT still verifies, but the device is gone: no new vehicles on a dead account
    r = await client.post("/vehicles", json={"vehicle_id": random_plate()}, headers=owner)
    assert r.status_code == 401
    neighbour = await register(client)
    assert (await send_alert(client, neighbour, vehicle["qr_code_token"])).status_code == 404


async def test_cleanup_removes_expired_alerts(client):
    _, vehicle = await owner_with_vehicle(client)
    neighbour = await register(client)
    alert = (await send_alert(client, neighbour, vehicle["qr_code_token"])).json()
    async with async_session_maker() as db:
        await db.execute(
            update(Alert).where(Alert.id == uuid.UUID(alert["id"])).values(expires_at=utcnow() - timedelta(seconds=1))
        )
        await db.commit()
    result = await run_cleanup_once(async_session_maker)
    assert result["alerts"] >= 1
