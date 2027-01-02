import json
import os
import re
import uuid
from datetime import timedelta
from pathlib import Path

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
    web: list = []
    web_status = 201

    def __init__(self, *a, **kw):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def post(self, url, json=None, headers=None, content=None):
        if content is not None:   # a browser's push service
            FakeExpo.web.append((url, content, headers))
            return httpx.Response(FakeExpo.web_status)
        FakeExpo.sent.append(json)
        tickets = FakeExpo.tickets or [{"status": "ok", "id": "t"} for _ in json]
        return httpx.Response(200, json={"data": tickets})


@pytest.fixture(autouse=True)
def fake_expo(monkeypatch):
    FakeExpo.sent = []
    FakeExpo.tickets = []
    FakeExpo.web = []
    FakeExpo.web_status = 201
    monkeypatch.setattr(push_service, "http_client_factory", FakeExpo)
    return FakeExpo


async def register(client, locale=None) -> dict:
    body = {"device_id": uuid.uuid4().hex}
    if locale:
        body["locale"] = locale
    r = await client.post("/auth/register", json=body)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


async def owner_with_vehicle(client, nickname="Blue Clio"):
    owner = await register(client)
    r = await client.post("/vehicles", json={"nickname": nickname}, headers=owner)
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
    assert alert["delivery"] == "sent"
    fetched = (await client.get(f"/alerts/{alert['id']}", headers=owner)).json()
    assert fetched["notification_sent_at"] is not None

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
    fetched = (await client.get(f"/alerts/{alert['id']}", headers=owner)).json()
    assert fetched["notification_sent_at"] is None
    assert alert["delivery"] == "failed"

    fake_expo.sent = []
    neighbour2 = await register(client)
    await send_alert(client, neighbour2, vehicle["qr_code_token"])
    assert fake_expo.sent == []   # token deactivated, nothing sent the second time


async def test_push_token_rejects_non_expo_values(client):
    owner = await register(client)
    r = await client.post("/push/token", json={"token": "not-a-push-token", "platform": "ios"}, headers=owner)
    assert r.status_code == 422


async def test_vehicle_cap(client):
    owner = await register(client)
    for _ in range(5):
        assert (await client.post("/vehicles", json={}, headers=owner)).status_code == 201
    assert (await client.post("/vehicles", json={}, headers=owner)).status_code == 400


async def test_plate_from_older_apps_is_ignored_and_not_stored(client):
    owner, other = await register(client), await register(client)
    for phone in (owner, other):   # no longer a way to claim, or be locked out of, a plate
        r = await client.post("/vehicles", json={"vehicle_id": "AA-12-BB", "nickname": "Clio"}, headers=phone)
        assert r.status_code == 201
    async with async_session_maker() as db:
        assert await db.scalar(text("SELECT count(*) FROM vehicles WHERE vehicle_id_hash IS NOT NULL")) == 0


async def test_delete_my_data_revokes_token(client):
    owner, vehicle = await owner_with_vehicle(client)
    assert (await client.delete("/auth/me", headers=owner)).status_code == 204
    # the JWT still verifies, but the device is gone: no new vehicles on a dead account
    r = await client.post("/vehicles", json={}, headers=owner)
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


@pytest.fixture
async def web():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="https://test") as c:
        yield c


async def test_migrations_recorded():
    async with async_session_maker() as db:
        versions = set((await db.execute(text("SELECT version FROM schema_migrations"))).scalars().all())
    assert {"001_initial_schema", "002_web_alerts_locale_notes", "003_recovery_code_delivery", "004_codes_members_email", "005_short_codes_plates_admin", "006_web_push"} <= versions


async def test_owner_gets_push_in_their_language(client, fake_expo):
    owner = await register(client, locale="pt-PT")
    r = await client.post("/vehicles", json={}, headers=owner)
    await client.post("/push/token", json={"token": "ExponentPushToken[ptowner00001]", "platform": "ios"}, headers=owner)
    neighbour = await register(client)
    await send_alert(client, neighbour, r.json()["qr_code_token"], "towing_risk")
    assert fake_expo.sent[0][0]["body"] == "O seu carro pode ser rebocado"


async def test_alert_without_location(client):
    _, vehicle = await owner_with_vehicle(client)
    neighbour = await register(client)
    r = await client.post("/alerts", json={"vehicle_qr_token": vehicle["qr_code_token"], "alert_type": "general"}, headers=neighbour)
    assert r.status_code == 201 and r.json()["latitude"] is None


async def test_sender_hears_back(client, fake_expo):
    owner, vehicle = await owner_with_vehicle(client)
    neighbour = await register(client, locale="en")
    await client.post("/push/token", json={"token": "ExponentPushToken[sender000001]", "platform": "android"}, headers=neighbour)
    alert = (await send_alert(client, neighbour, vehicle["qr_code_token"])).json()
    fake_expo.sent = []
    await client.post(f"/alerts/{alert['id']}/acknowledge", headers=owner)
    assert fake_expo.sent[0][0]["to"] == "ExponentPushToken[sender000001]"
    assert fake_expo.sent[0][0]["data"]["status"] == "acknowledged"
    await client.post(f"/alerts/{alert['id']}/acknowledge", headers=owner)   # no change, no second push
    assert len(fake_expo.sent) == 1
    sent = (await client.get("/alerts/sent", headers=neighbour)).json()["alerts"]
    assert sent[0]["id"] == alert["id"] and sent[0]["status"] == "acknowledged"
    assert sent[0]["vehicle_nickname"] == "Blue Clio"


async def test_driver_note_on_web_page(client, web):
    owner, vehicle = await owner_with_vehicle(client, nickname="Carro <azul>")
    r = await client.patch(f"/vehicles/{vehicle['id']}", json={"driver_note": "Volto em 10 min"}, headers=owner)
    assert r.json()["driver_note"] == "Volto em 10 min"
    page = await web.get(f"/vehicle/{vehicle['qr_code_token']}", headers={"Accept-Language": "pt-PT,pt;q=0.9"})
    assert page.status_code == 200
    assert "Volto em 10 min" in page.text and "Avisar o dono" in page.text
    assert "Carro &lt;azul&gt;" in page.text           # escaped
    assert "nonce-" in page.headers["content-security-policy"]
    en = await web.get(f"/vehicle/{vehicle['qr_code_token']}?lang=en")
    assert "Alert the owner" in en.text


async def test_unknown_sticker_page(web):
    page = await web.get("/vehicle/doesnotexist000000000000")
    assert page.status_code == 404 and "não está ativo" in page.text


async def test_web_alert_round_trip(client, web, fake_expo):
    owner, vehicle = await owner_with_vehicle(client)
    await client.post("/push/token", json={"token": "ExponentPushToken[webowner0001]", "platform": "ios"}, headers=owner)
    token = vehicle["qr_code_token"]
    r = await web.post(f"/vehicle/{token}/alert", json={"alert_type": "LIGHTS_ON"})
    assert r.status_code == 201, r.text
    assert "va_sid" in r.headers.get("set-cookie", "")
    key = r.json()["status_key"]
    assert r.json()["delivery"] == "sent"
    assert fake_expo.sent and fake_expo.sent[0][0]["to"] == "ExponentPushToken[webowner0001]"

    assert (await web.get(f"/vehicle/status/{key}")).json()["status"] == "active"
    alerts = (await client.get("/alerts", headers=owner)).json()["alerts"]
    await client.post(f"/alerts/{alerts[0]['id']}/resolve", headers=owner)
    assert (await web.get(f"/vehicle/status/{key}")).json()["status"] == "resolved"

    # same browser (cookie kept), same car: cooldown
    again = await web.post(f"/vehicle/{token}/alert", json={"alert_type": "window_open"})
    assert again.status_code == 429 and again.json()["code"] == "cooldown"


async def test_web_alert_refuses_cross_site(client, web):
    _, vehicle = await owner_with_vehicle(client)
    r = await web.post(f"/vehicle/{vehicle['qr_code_token']}/alert", json={"alert_type": "general"},
                       headers={"Sec-Fetch-Site": "cross-site"})
    assert r.status_code == 403


async def test_status_key_never_leaks_to_owner(client, web):
    owner, vehicle = await owner_with_vehicle(client)
    await web.post(f"/vehicle/{vehicle['qr_code_token']}/alert", json={"alert_type": "general"})
    alert = (await client.get("/alerts", headers=owner)).json()["alerts"][0]
    assert "status_key" not in alert


async def test_browser_root_gets_landing_page(web):
    r = await web.get("/", headers={"Accept": "text/html"})
    assert r.status_code == 200 and "VizinhoAlert" in r.text
    assert (await web.get("/")).json()["version"] == "1.4.0"


async def test_sender_is_told_when_owner_cannot_be_reached(client, web, fake_expo):
    _, vehicle = await owner_with_vehicle(client)   # no push token: notifications never set up
    neighbour = await register(client)
    alert = (await send_alert(client, neighbour, vehicle["qr_code_token"])).json()
    assert alert["delivery"] == "failed" and fake_expo.sent == []
    sent = (await client.get("/alerts/sent", headers=neighbour)).json()["alerts"]
    assert sent[0]["delivery"] == "failed"

    r = await web.post(f"/vehicle/{vehicle['qr_code_token']}/alert", json={"alert_type": "general"})
    assert r.status_code == 201 and r.json()["delivery"] == "failed"
    status = (await web.get(f"/vehicle/status/{r.json()['status_key']}")).json()
    assert status["delivery"] == "failed"


async def test_slow_push_answers_pending_then_sent(client, fake_expo, monkeypatch):
    import asyncio
    from app.services import alert_service
    release = asyncio.Event()

    class SlowExpo(fake_expo):
        async def post(self, *a, **kw):
            await release.wait()
            return await super().post(*a, **kw)

    monkeypatch.setattr(push_service, "http_client_factory", SlowExpo)
    monkeypatch.setattr(alert_service, "NOTIFY_WAIT_SECONDS", 0.2)
    owner, vehicle = await owner_with_vehicle(client)
    await client.post("/push/token", json={"token": "ExponentPushToken[slowowner001]", "platform": "ios"}, headers=owner)
    neighbour = await register(client)
    alert = (await send_alert(client, neighbour, vehicle["qr_code_token"])).json()
    assert alert["delivery"] == "pending"
    tasks = list(alert_service._running)
    release.set()
    await asyncio.gather(*tasks)
    sent = (await client.get("/alerts/sent", headers=neighbour)).json()["alerts"]
    assert sent[0]["delivery"] == "sent"


async def redeem(client, headers, code):
    return await client.post("/vehicles/redeem", json={"code": code}, headers=headers)


async def test_recovery_code_moves_vehicle_to_new_phone(client, fake_expo):
    old, vehicle = await owner_with_vehicle(client, nickname="Clio")
    assert vehicle["has_recovery_code"] is False
    neighbour = await register(client)
    await send_alert(client, neighbour, vehicle["qr_code_token"])
    code = (await client.post(f"/vehicles/{vehicle['id']}/recovery-code", headers=old)).json()["code"]
    listed = (await client.get("/vehicles", headers=old)).json()[0]
    assert listed["has_recovery_code"] is True and "recovery_code_hash" not in listed

    new = await register(client)
    for _ in range(2):   # retrying after a lost reply is harmless
        r = await redeem(client, new, code.lower().replace("-", " "))
        assert r.status_code == 200 and r.json()["kind"] == "recovered", r.text
    moved = r.json()["vehicle"]
    assert moved["qr_code_token"] == vehicle["qr_code_token"] and moved["nickname"] == "Clio"
    assert (await client.get("/alerts", headers=new)).json()["total"] == 1   # history came along
    assert (await client.get("/vehicles", headers=old)).json() == []
    assert (await client.get("/alerts", headers=old)).json()["total"] == 0

    await client.post("/push/token", json={"token": "ExponentPushToken[newphone0001]", "platform": "ios"}, headers=new)
    another = await register(client)
    await send_alert(client, another, vehicle["qr_code_token"])
    assert fake_expo.sent[0][0]["to"] == "ExponentPushToken[newphone0001]"


async def test_redeem_refuses_wrong_or_replaced_codes(client):
    owner, vehicle = await owner_with_vehicle(client)
    other = await register(client)
    url = f"/vehicles/{vehicle['id']}/recovery-code"
    assert (await client.post(url, headers=other)).status_code == 404   # not their vehicle
    first = (await client.post(url, headers=owner)).json()["code"]
    second = (await client.post(url, headers=owner)).json()["code"]
    assert (await redeem(client, other, "AAAA-AAAA-AAAA")).status_code == 404
    assert (await redeem(client, other, first)).status_code == 404
    for _ in range(5):
        await client.post("/vehicles", json={}, headers=other)
    assert (await redeem(client, other, second)).status_code == 400   # five-vehicle cap still applies
    assert len((await client.get("/vehicles", headers=owner)).json()) == 1


async def make_sticker(code):
    import secrets
    from app.core.security import hash_code
    from app.models.sticker import Sticker
    token = secrets.token_urlsafe(32)
    async with async_session_maker() as db:
        db.add(Sticker(qr_code_token=token, activation_code_hash=hash_code(code), batch="test"))
        await db.commit()
    return token


async def test_printed_sticker_needs_its_activation_code(client, web):
    from app.core.security import generate_code
    code = generate_code()
    token = await make_sticker(code)
    owner, thief = await register(client), await register(client)
    page = await web.get(f"/vehicle/{token}?lang=en")
    assert page.status_code == 200 and "been activated yet" in page.text
    assert (await send_alert(client, thief, token)).status_code == 404
    assert (await redeem(client, thief, token[:12])).status_code == 404   # the QR alone proves nothing

    for _ in range(2):
        r = await redeem(client, owner, code)
        assert r.status_code == 200 and r.json()["kind"] == "activated"
    vehicle = r.json()["vehicle"]
    assert vehicle["qr_code_token"] == token and vehicle["is_verified"] is True
    assert len((await client.get("/vehicles", headers=owner)).json()) == 1
    assert (await redeem(client, thief, code)).status_code == 404   # one sticker, one owner
    assert (await send_alert(client, thief, token)).status_code == 201

    # deleting the car frees the sticker for whoever holds the slip
    await client.delete(f"/vehicles/{vehicle['id']}", headers=owner)
    assert (await redeem(client, thief, code)).json()["kind"] == "activated"


async def verified_car(client):
    from app.core.security import generate_code
    code = generate_code()
    token = await make_sticker(code)
    owner = await register(client)
    return owner, (await redeem(client, owner, code)).json()["vehicle"], token


async def plate_tasks():
    """Plate alerts run apart from the request; wait for them."""
    import asyncio
    from app.services.alert_service import _running
    await asyncio.gather(*list(_running))


async def test_short_code_opens_the_car(client, web):
    from app.models.vehicle import Vehicle
    owner, vehicle = await owner_with_vehicle(client)
    neighbour = await register(client)
    async with async_session_maker() as db:
        code = await db.scalar(text("SELECT short_code FROM vehicles WHERE id = :i"), {"i": vehicle["id"]})
    typed = f"{code[:3]} {code[3:]}".lower()
    r = await client.post("/alerts/find-code", json={"code": typed}, headers=neighbour)
    assert r.json() == {"qr_code_token": vehicle["qr_code_token"]}
    assert (await client.post("/alerts/find-code", json={"code": "222222"}, headers=neighbour)).status_code == 404
    r = await web.get("/vehicle/find", params={"code": typed, "lang": "en"})
    assert r.status_code == 303 and r.headers["location"] == f"/vehicle/{vehicle['qr_code_token']}?lang=en"
    r = await web.get("/vehicle/find", params={"code": "<b>", "lang": "en"})
    assert r.status_code == 404 and "No sticker has that code" in r.text and "<b>&" not in r.text

    # a car from before short codes gets one when its sticker is opened
    async with async_session_maker() as db:
        await db.execute(update(Vehicle).where(Vehicle.id == uuid.UUID(vehicle["id"])).values(short_code=None))
        await db.commit()
    await client.get(f"/vehicles/{vehicle['id']}/qr", headers=owner)
    async with async_session_maker() as db:
        assert await db.scalar(text("SELECT short_code FROM vehicles WHERE id = :i"), {"i": vehicle["id"]})


async def test_plate_alert_reaches_owner_without_telling_the_sender(client, web, fake_expo):
    owner, vehicle, _ = await verified_car(client)
    url = f"/vehicles/{vehicle['id']}/plate"
    assert (await client.put(url, json={"plate": "A-1"}, headers=owner)).status_code == 422
    r = await client.put(url, json={"plate": "zz-12-yy"}, headers=owner)
    assert r.json()["has_plate"] is True and "plate_hash" not in r.json()
    await client.post("/push/token", json={"token": "ExponentPushToken[plateowner01]", "platform": "ios"}, headers=owner)

    sender = await register(client)
    answers = []
    for plate in ("ZZ 12 YY", "QQ 99 QQ"):   # registered, not registered
        r = await client.post("/alerts/by-plate", json={"plate": plate, "alert_type": "lights_on"}, headers=sender)
        answers.append((r.status_code, r.json()))
        await plate_tasks()
    assert answers[0] == answers[1] == (202, {"status": "received"})
    assert len(fake_expo.sent) == 1
    alerts = (await client.get("/alerts", headers=owner)).json()["alerts"]
    assert len(alerts) == 1 and alerts[0]["via_plate"] is True and alerts[0]["latitude"] is None
    assert (await client.get("/alerts/sent", headers=sender)).json()["alerts"] == []

    # the owner's answer isn't pushed to the sender either
    await client.post("/push/token", json={"token": "ExponentPushToken[platesender1]", "platform": "ios"}, headers=sender)
    await client.post(f"/alerts/{alerts[0]['id']}/acknowledge", headers=owner)
    assert len(fake_expo.sent) == 1

    r = await web.post("/vehicle/find/alert", json={"plate": "zz12yy", "alert_type": "general"})
    assert r.status_code == 202 and r.json() == {"status": "received"}
    await plate_tasks()
    assert (await client.get("/alerts", headers=owner)).json()["total"] == 2
    r = await web.post("/vehicle/find/alert", json={"plate": "zz12yy", "alert_type": "general"},
                       headers={"Sec-Fetch-Site": "cross-site"})
    assert r.status_code == 403

    assert (await client.delete(url, headers=owner)).json()["has_plate"] is False


async def test_plate_alerts_do_not_count_towards_other_limits(client):
    """Otherwise a sender could tell a plate is registered by being refused afterwards."""
    from app.core.config import settings
    owner, vehicle, token = await verified_car(client)
    sender = await register(client)
    sender_id = uuid.UUID((await client.get("/auth/me", headers=sender)).json()["id"])
    async with async_session_maker() as db:
        db.add_all(Alert(sender_device_id=sender_id, vehicle_id=uuid.UUID(vehicle["id"]), alert_type="general",
                         via_plate=True, created_at=utcnow() - timedelta(minutes=1))
                   for _ in range(settings.RATE_LIMIT_ALERTS_PER_HOUR))
        await db.commit()
    assert (await send_alert(client, sender, token)).status_code == 201


async def test_owner_gets_alerts_in_the_browser(client, fake_expo):
    import json
    import http_ece
    import jwt
    from cryptography.hazmat.primitives.asymmetric import ec
    from app.services.web_push import _raw, b64decode, b64encode
    owner, vehicle = await owner_with_vehicle(client)
    browser, secret = ec.generate_private_key(ec.SECP256R1()), b"0123456789abcdef"
    endpoint = "https://fcm.googleapis.com/fcm/send/" + "x" * 300
    sub = {"endpoint": endpoint, "expirationTime": None, "keys": {"p256dh": b64encode(_raw(browser)), "auth": b64encode(secret)}}
    for bad in ("http://fcm.googleapis.com/x", "https://169.254.169.254/x", "https://evilpush.apple.com/x",
                "https://fcm.googleapis.com.evil.com/x", "https://fcm.googleapis.com:8000/x", "https://a@fcm.googleapis.com/x"):
        assert (await client.post("/push/web", json={**sub, "endpoint": bad}, headers=owner)).status_code == 422, bad
    assert (await client.post("/push/web", json={**sub, "keys": {"p256dh": "AAAA", "auth": "AAAA"}}, headers=owner)).status_code == 422
    assert (await client.post("/push/web", json=sub)).status_code in (401, 403)
    for _ in range(2):   # the web app sends it again on every visit
        assert (await client.post("/push/web", json=sub, headers=owner)).status_code == 201

    sender = await register(client)
    alert = (await send_alert(client, sender, vehicle["qr_code_token"])).json()
    assert alert["delivery"] == "sent" and fake_expo.sent == []
    url, content, headers = fake_expo.web.pop()
    assert url == endpoint and b"Blue Clio" not in content
    message = json.loads(http_ece.decrypt(content, private_key=browser, auth_secret=secret, version="aes128gcm"))
    assert "Blue Clio" in message["title"] and message["data"]["alert_id"] == alert["id"]
    token, key = re.fullmatch(r"vapid t=(\S+), k=(\S+)", headers["Authorization"]).groups()
    assert key == (await client.get("/push/web-key")).json()["public_key"]
    public = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), b64decode(key))
    assert jwt.decode(token, public, algorithms=["ES256"], audience="https://fcm.googleapis.com")["sub"].startswith("https://")

    fake_expo.web_status = 410   # notifications turned off in the browser
    alert = (await send_alert(client, await register(client), vehicle["qr_code_token"])).json()
    assert alert["delivery"] == "failed" and len(fake_expo.web) == 1
    await send_alert(client, await register(client), vehicle["qr_code_token"])
    assert len(fake_expo.web) == 1   # not tried again


async def test_plate_rules(client):
    owner, home_printed = await owner_with_vehicle(client)
    r = await client.put(f"/vehicles/{home_printed['id']}/plate", json={"plate": "AA-00-AA"}, headers=owner)
    assert r.status_code == 403   # needs a verified sticker
    a, car_a, _ = await verified_car(client)
    b, car_b, _ = await verified_car(client)
    for phone, car in ((a, car_a), (b, car_b)):   # a false claim can't lock the real owner out
        assert (await client.put(f"/vehicles/{car['id']}/plate", json={"plate": "AA-00-AA"}, headers=phone)).status_code == 200
    assert (await client.put(f"/vehicles/{car_a['id']}/plate", json={"plate": "AA-00-AA"}, headers=b)).status_code == 404


@pytest.fixture
async def admin(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "ADMIN_PASSWORD", "correct horse battery")
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c:
        yield c


async def sign_in(admin):
    r = await admin.post("/admin/login", data={"password": "correct horse battery"})
    assert r.status_code == 303 and "httponly" in r.headers["set-cookie"].lower()


async def test_admin_is_closed_without_a_session(client, web, admin, monkeypatch):
    from app.core.config import settings
    assert (await admin.get("/admin")).headers["location"] == "/admin/login"
    some = uuid.uuid4()
    for path in ("/admin/batches", f"/admin/stickers/{some}/code", f"/admin/stickers/{some}/cancel"):
        r = await admin.post(path, data={"name": "x", "count": "1"})
        assert r.status_code == 303 and r.headers["location"] == "/admin/login"
    assert (await admin.post("/admin/login", data={"password": "wrong"})).status_code == 401
    # a phone's token is not an admin session
    phone = (await register(client))["Authorization"].split()[1]
    assert (await admin.get("/admin", cookies={"va_admin": phone})).status_code == 303
    admin.cookies.clear()

    await sign_in(admin)
    assert (await admin.get("/admin")).status_code == 200
    r = await admin.post("/admin/batches", data={"name": "x", "count": "1"}, headers={"Sec-Fetch-Site": "cross-site"})
    assert r.status_code == 403
    monkeypatch.setattr(settings, "ADMIN_PASSWORD", "another long password")   # signs everyone out
    assert (await admin.get("/admin")).status_code == 303
    monkeypatch.setattr(settings, "ADMIN_PASSWORD", "short")
    assert (await admin.get("/admin/login")).status_code == 404


async def test_admin_manages_stickers(client, web, admin):
    import re
    from app.models.sticker import Sticker
    from sqlalchemy import select
    await sign_in(admin)
    name = "Garage <2> & co"
    r = await admin.post("/admin/batches", data={"name": name, "count": "2"})
    assert r.content[:4] == b"%PDF" and "Garage-2-co.pdf" in r.headers["content-disposition"]
    assert "Garage &lt;2&gt; &amp; co" in (await admin.get("/admin")).text
    page = await admin.get("/admin/stickers", params={"batch": name, "status": "waiting"})
    assert page.text.count('class="st waiting"') == 2
    async with async_session_maker() as db:
        sticker = (await db.execute(select(Sticker).where(Sticker.batch == name))).scalars().first()
    url = f"/admin/stickers/{sticker.id}"
    typed = f" {sticker.short_code[:3].lower()} {sticker.short_code[3:].lower()}"
    assert url in (await admin.get("/admin/stickers", params={"q": typed})).text
    assert "No sticker matches" in (await admin.get("/admin/stickers", params={"q": "100%"})).text

    codes = [re.search(r'class="big">([^<]+)<', (await admin.post(f"{url}/code")).text).group(1) for _ in range(2)]
    owner = await register(client)
    assert (await redeem(client, owner, codes[0])).status_code == 404   # replaced
    car = (await redeem(client, owner, codes[1])).json()["vehicle"]
    await client.put(f"/vehicles/{car['id']}/plate", json={"plate": "AA-11-AA"}, headers=owner)
    assert "Activated" in (await admin.get(url)).text
    assert (await admin.post(f"{url}/code")).status_code == 409

    assert (await admin.post(f"{url}/cancel")).status_code == 303
    assert "Cancelled" in (await admin.get(url)).text
    assert (await web.get(f"/vehicle/{sticker.qr_code_token}")).status_code == 404
    assert (await web.get("/vehicle/find", params={"code": sticker.short_code})).status_code == 404
    assert (await redeem(client, owner, codes[1])).status_code == 404
    kept = (await client.get("/vehicles", headers=owner)).json()[0]
    assert kept["id"] == car["id"] and kept["qr_code_token"] != sticker.qr_code_token
    assert kept["is_verified"] is False and kept["has_plate"] is False


async def test_admin_overview_counts(client, admin):
    import re
    from app.models.alert import Alert, AlertType
    await sign_in(admin)
    for days in ("7", "14", "30"):   # also on an empty database
        assert (await admin.get("/admin", params={"days": days})).status_code == 200
    assert (await admin.get("/admin", params={"days": "9"})).status_code == 422

    async def figures(days):
        text = (await admin.get("/admin", params={"days": days})).text
        per_day = [(int(a), int(b)) for a, b in re.findall(r'data-a="(\d+)" data-b="(\d+)"', text)]
        return text, per_day

    _, before_30 = await figures("30")
    owner, sender = await register(client), await register(client)
    car = (await client.post("/vehicles", json={"nickname": "Clio"}, headers=owner)).json()
    async with async_session_maker() as db:
        from app.models.device import Device
        from sqlalchemy import select
        device = (await db.execute(select(Device.id).order_by(Device.created_at.desc()).limit(1))).scalar_one()
        for age, ok in ((0, True), (0, False), (3, True), (10, True)):
            at = utcnow() - timedelta(days=age)
            db.add(Alert(sender_device_id=device, vehicle_id=uuid.UUID(car["id"]), alert_type=AlertType.LIGHTS_ON,
                         created_at=at, notification_sent_at=at if ok else None, acknowledged_at=at if ok else None))
        await db.commit()
    text, week = await figures("7")
    _, month = await figures("30")
    assert len(week) == 7 and len(month) == 30
    assert sum(map(sum, month)) - sum(map(sum, before_30)) == 4
    assert week[-1][1] >= 1 and week[-4][0] >= 1
    assert "than the 7 days before" in text or "same as the 7 days before" in text
    assert "Clio" not in text and car["id"] not in text   # never says whose car


async def test_sticker_batch_tool(tmp_path, monkeypatch):
    from app.models.sticker import Sticker
    from app.tools.make_stickers import make_batch
    from sqlalchemy import func, select
    out = tmp_path / "s.pdf"
    await make_batch(5, "garage-1", out)
    from PIL import PdfParser
    with PdfParser.PdfParser(str(out)) as pdf:
        assert len(pdf.pages) == 2   # four stickers a page; no page overwrites another
    assert out.stat().st_mode & 0o077 == 0   # it holds the codes
    other = tmp_path / "t.pdf"
    with pytest.raises(Exception):
        await make_batch(1, "x" * 51, other)   # the database refuses the label
    assert not other.exists()
    with monkeypatch.context() as m, pytest.raises(OSError):
        m.setattr("PIL.Image.Image.save", lambda *_, **__: (_ for _ in ()).throw(OSError("disk full")))
        await make_batch(1, "garage-1", other)
    assert not other.exists()
    async with async_session_maker() as db:
        assert await db.scalar(select(func.count(Sticker.id)).where(Sticker.batch == "garage-1")) == 5


async def test_shared_vehicle(client, fake_expo):
    owner, vehicle = await owner_with_vehicle(client)
    partner, stranger = await register(client), await register(client)
    url = f"/vehicles/{vehicle['id']}"
    code = (await client.post(f"{url}/share-code", headers=owner)).json()["code"]
    joined = (await redeem(client, partner, code)).json()
    assert joined["kind"] == "joined" and joined["vehicle"]["role"] == "member"
    assert (await redeem(client, stranger, code)).status_code == 404   # works once
    assert (await client.get("/vehicles", headers=owner)).json()[0]["shared_with"] == 1

    for name, phone in (("owner", owner), ("partner", partner)):
        await client.post("/push/token", json={"token": f"ExponentPushToken[{name}share01]", "platform": "ios"}, headers=phone)
    alert = (await send_alert(client, stranger, vehicle["qr_code_token"])).json()
    assert {m[0]["to"] for m in fake_expo.sent} == {"ExponentPushToken[ownershare01]", "ExponentPushToken[partnershare01]"}
    r = await client.post(f"/alerts/{alert['id']}/acknowledge", headers=partner)
    assert r.json()["status"] == "acknowledged"
    assert (await send_alert(client, partner, vehicle["qr_code_token"])).status_code == 400   # own car

    # only the owner hands out codes
    for path in ("recovery-code", "share-code"):
        assert (await client.post(f"{url}/{path}", headers=partner)).status_code == 404
    assert (await client.delete(f"{url}/members", headers=partner)).status_code == 404

    # a partner who deletes the car only leaves it
    assert (await client.delete(url, headers=partner)).status_code == 204
    assert (await client.get("/vehicles", headers=partner)).json() == []
    assert len((await client.get("/vehicles", headers=owner)).json()) == 1

    code = (await client.post(f"{url}/share-code", headers=owner)).json()["code"]
    await redeem(client, partner, code)
    assert (await client.delete(f"{url}/members", headers=owner)).status_code == 204
    assert (await client.get("/alerts", headers=partner)).json()["total"] == 0


async def test_expired_share_code(client):
    from app.models.vehicle import Vehicle
    owner, vehicle = await owner_with_vehicle(client)
    code = (await client.post(f"/vehicles/{vehicle['id']}/share-code", headers=owner)).json()["code"]
    async with async_session_maker() as db:
        await db.execute(update(Vehicle).where(Vehicle.id == uuid.UUID(vehicle["id"]))
                         .values(share_code_expires_at=utcnow() - timedelta(seconds=1)))
        await db.commit()
    assert (await redeem(client, await register(client), code)).status_code == 404


@pytest.fixture
def mailbox(monkeypatch):
    from app.core.config import settings
    from app.services import email_service
    sent = []
    monkeypatch.setattr(settings, "SMTP_HOST", "smtp.test")
    monkeypatch.setattr(settings, "SMTP_FROM", "VizinhoAlert <a@test.eu>")
    monkeypatch.setattr(email_service, "_send", lambda to, subject, body: sent.append((to, subject, body)))
    return sent


async def test_email_is_the_backup_for_push(client, web, mailbox, fake_expo):
    owner, vehicle = await owner_with_vehicle(client)
    assert (await client.put("/auth/me/email", json={"email": "not an email"}, headers=owner)).status_code == 422
    r = await client.put("/auth/me/email", json={"email": "dona@example.pt"}, headers=owner)
    assert r.json()["email"] is None and r.json()["email_pending"] == "dona@example.pt"
    assert (await client.put("/auth/me/email", json={"email": "x@example.pt"}, headers=owner)).status_code == 429

    first = await register(client)   # not verified yet: nothing may be sent there
    assert (await send_alert(client, first, vehicle["qr_code_token"])).json()["delivery"] == "failed"
    assert len(mailbox) == 1

    code = mailbox[0][1].split()[0]
    wrong = "000000" if code != "000000" else "111111"
    assert (await client.post("/auth/me/email/verify", json={"code": wrong}, headers=owner)).status_code == 400
    r = await client.post("/auth/me/email/verify", json={"code": code}, headers=owner)
    assert r.status_code == 200 and r.json()["email"] == "dona@example.pt"

    second = await register(client)
    assert (await send_alert(client, second, vehicle["qr_code_token"])).json()["delivery"] == "emailed"
    assert mailbox[-1][0] == "dona@example.pt" and len(mailbox) == 2

    await client.post("/push/token", json={"token": "ExponentPushToken[mailowner001]", "platform": "ios"}, headers=owner)
    third = await register(client)
    assert (await send_alert(client, third, vehicle["qr_code_token"])).json()["delivery"] == "sent"
    assert len(mailbox) == 2   # push worked, no email

    assert (await client.delete("/auth/me/email", headers=owner)).json()["email"] is None


async def age_email_code(**delta):
    async with async_session_maker() as db:
        await db.execute(update(Device).where(Device.email_code_sent_at.is_not(None))
                         .values(email_code_sent_at=utcnow() - timedelta(**delta)))
        await db.commit()


async def test_email_guesses_are_capped_across_codes(client, mailbox):
    owner = await register(client)
    ask = lambda: client.put("/auth/me/email", json={"email": "dona@example.pt"}, headers=owner)
    for _ in range(2):
        assert (await ask()).status_code == 200
        code = mailbox[-1][1].split()[0]
        wrong = "000000" if code != "000000" else "111111"
        for _ in range(5):
            await client.post("/auth/me/email/verify", json={"code": wrong}, headers=owner)
        await age_email_code(minutes=2)
    assert (await client.post("/auth/me/email/verify", json={"code": code}, headers=owner)).status_code == 400
    assert (await ask()).status_code == 429
    await age_email_code(days=2)
    assert (await ask()).status_code == 200


async def test_parallel_email_requests_send_one_code(client, mailbox):
    import asyncio
    owner = await register(client)
    device_id = uuid.UUID((await client.get("/auth/me", headers=owner)).json()["id"])
    # Another request has just stored its code but hasn't committed yet.
    async with async_session_maker() as db:
        await db.execute(update(Device).where(Device.id == device_id).values(email_code_sent_at=utcnow()))
        second = asyncio.create_task(client.put("/auth/me/email", json={"email": "d@example.pt"}, headers=owner))
        await asyncio.sleep(0.5)
        await db.commit()
    assert (await second).status_code == 429 and mailbox == []


async def test_email_that_cannot_be_sent_can_be_retried(client, mailbox, monkeypatch):
    from app.services import email_service
    owner = await register(client)
    working = email_service._send

    def broken(*_):
        raise OSError("down")
    monkeypatch.setattr(email_service, "_send", broken)
    assert (await client.put("/auth/me/email", json={"email": "d@example.pt"}, headers=owner)).status_code == 502
    assert (await client.get("/auth/me", headers=owner)).json()["email_pending"] is None
    monkeypatch.setattr(email_service, "_send", working)
    assert (await client.put("/auth/me/email", json={"email": "d@example.pt"}, headers=owner)).status_code == 200


async def test_email_is_off_without_smtp(client):
    owner = await register(client)
    assert (await client.get("/auth/me", headers=owner)).json()["email_available"] is False
    assert (await client.put("/auth/me/email", json={"email": "a@b.pt"}, headers=owner)).status_code == 503


async def test_position_is_rounded(client, web):
    owner, vehicle = await owner_with_vehicle(client)
    body = {"alert_type": "general", "latitude": 38.7223341, "longitude": -9.1393366}
    await client.post("/alerts", json={**body, "vehicle_qr_token": vehicle["qr_code_token"]}, headers=await register(client))
    await web.post(f"/vehicle/{vehicle['qr_code_token']}/alert", json=body)
    alerts = (await client.get("/alerts", headers=owner)).json()["alerts"]
    assert [(a["latitude"], a["longitude"]) for a in alerts] == [(38.722, -9.139)] * 2


async def test_privacy_page(web, monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "PRIVACY_CONTROLLER", "Example <Lda>")
    monkeypatch.setattr(settings, "PRIVACY_EMAIL", "privacidade@example.pt")
    pt, en = await web.get("/privacy?lang=pt"), await web.get("/privacy?lang=en")
    assert "Os seus direitos" in pt.text and "Your rights" in en.text
    assert "Example &lt;Lda&gt;" in pt.text and "mailto:privacidade@example.pt" in en.text
    assert "{" not in en.text.split("<main>")[1]   # every number filled in
    assert "/privacy?lang=en" in (await web.get("/?lang=en", headers={"Accept": "text/html"})).text


async def test_simultaneous_registrations_respect_the_cap(client, monkeypatch):
    import asyncio
    from app.api.routes import vehicles as routes
    real_check = routes._check_vehicle_cap

    async def slow_check(*args):   # holds the gap between check and insert open
        await real_check(*args)
        await asyncio.sleep(0.2)

    monkeypatch.setattr(routes, "_check_vehicle_cap", slow_check)
    owner = await register(client)
    for _ in range(4):
        await client.post("/vehicles", json={}, headers=owner)
    results = await asyncio.gather(
        *(client.post("/vehicles", json={}, headers=owner) for _ in range(4))
    )
    assert sorted(r.status_code for r in results) == [201, 400, 400, 400]


async def test_home_page_and_web_app(web):
    for lang, text in (("pt", "Deixou as luzes acesas?"), ("en", "Left your lights on?")):
        r = await web.get("/", params={"lang": lang}, headers={"Accept": "text/html"})
        assert r.status_code == 200 and text in r.text and "/app/" in r.text
        for name in set(re.findall(r"(?<=[\"(])/static/[\w/-]+\.\w+", r.text)):
            assert (await web.get(name)).status_code == 200, name
    assert (await web.get("/", headers={"Accept": "application/json"})).json()["status"] == "operational"
    for flag in ("Português", "English"):
        assert f'aria-label="{flag}"' in r.text
    # The opening: a description, then every picture it lists.
    for name in ("wide", "phone"):
        address = re.search(rf"/static/walk/{name}\.bin\?v=\w+", r.text).group(0)
        pack = await web.get(address)
        assert "immutable" in pack.headers["cache-control"] and "content-encoding" not in pack.headers
        assert "immutable" not in (await web.get(address[:-3] + "xyz")).headers["cache-control"]
        start = 4 + int.from_bytes(pack.content[:4], "little")
        about = json.loads(pack.content[4:start])
        assert start + sum(about["size"]) == len(pack.content)
        assert sorted(about["order"]) == list(range(len(about["at"]))) and len(about["code"]) == len(about["at"])
        assert pack.content[start + 4:start + 12] == b"ftypavif"
    assert (await web.get("/static/space-grotesk-LICENSE.txt")).status_code == 404
    assert (await web.get("/static/..%2Flanding.py")).status_code == 404

    assert (await web.get("/app?tab=sent")).headers["location"] == "/app/?tab=sent"
    page = await web.get("/app/vehicles")   # the app's own address: the app decides what to show
    assert "script-src 'self';" in page.headers["content-security-policy"] and page.headers["cache-control"] == "no-cache"
    script = re.search(r'src="(/app/_expo/[^"]+)"', page.text).group(1)
    r = await web.get(script, headers={"Accept-Encoding": "gzip"})
    assert "immutable" in r.headers["cache-control"] and r.headers["content-encoding"] == "gzip" and len(r.content) > 500_000
    small = await web.get(script, headers={"Accept-Encoding": "br"})
    assert small.headers["content-encoding"] == "br"
    plain = await web.get(script, headers={"Accept-Encoding": "identity"})
    assert "content-encoding" not in plain.headers and len(plain.content) == len(r.content)
    assert (await web.get("/", headers={"Accept": "text/html"})).text.count(script) == 1   # fetched ahead
    assert (await web.get(script + ".br")).status_code == 404
    worker = await web.get("/app/sw.js")
    assert worker.headers["content-type"].startswith("text/javascript") and worker.headers["cache-control"] == "no-cache"
    for missing in ("/app/nope.js", "/app/SOURCE.txt", "/app/..%2Fapp%2Fmain.py"):
        assert (await web.get(missing)).status_code == 404, missing


def test_web_app_is_built_from_the_current_code():
    import runpy
    root = Path(__file__).resolve().parents[2]
    current = runpy.run_path(str(root / "scripts/source-hash.py"))["source_hash"]()
    assert (root / "backend/webapp/SOURCE").read_text().strip() == current, "Run `npm run build:web` and commit backend/webapp"
