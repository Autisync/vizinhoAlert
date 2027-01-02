"""
The web scan page: a neighbour points their phone camera at the sticker and alerts
the owner without installing anything. The browser gets an anonymous device through
a cookie, and all the app's anti-abuse rules apply, plus tighter limits per IP.
"""
import secrets
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import async_session_maker, get_db
from app.core.i18n import locale_from_accept_language, normalize_locale
from app.core.rate_limiter import limiter
from app.core.security import generate_anonymous_token, hash_device_id
from app.models.alert import Alert, AlertType
from app.models.device import Device
from app.models.sticker import Sticker
from app.schemas.alert import round_position
from app.schemas.vehicle import PlateRequest
from app.services import alert_service
from app.services.short_codes import find_token
from app.web.landing import home_page
from app.web.static_files import STATIC, STATIC_TYPES, static_url
from app.web.page import find_page as find_page_html, inactive_page, not_found_page, privacy_page, vehicle_page


router = APIRouter(include_in_schema=False)

COOKIE = "va_sid"
COOKIE_MAX_AGE = 365 * 24 * 3600


def _locale(request: Request, lang: Optional[str]) -> str:
    if lang:
        return normalize_locale(lang)
    return locale_from_accept_language(request.headers.get("accept-language"))


def _secure_headers(response: Response, nonce: str) -> Response:
    response.headers["Content-Security-Policy"] = (
        f"default-src 'none'; script-src 'nonce-{nonce}'; style-src 'nonce-{nonce}'; "
        "img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "geolocation=(self), camera=(), microphone=()"
    response.headers["Cache-Control"] = "no-store"
    return response


def _html(content: str, nonce: str, status_code: int = 200) -> HTMLResponse:
    return _secure_headers(HTMLResponse(content, status_code=status_code), nonce)


def _token_looks_valid(token: str) -> bool:
    return 16 <= len(token) <= 64 and all(c.isalnum() or c in "-_" for c in token)


def render_home(request: Request, lang: Optional[str] = None) -> HTMLResponse:
    nonce = secrets.token_urlsafe(16)
    return _html(home_page(_locale(request, lang), nonce), nonce)


@router.get("/static/{name:path}")
async def static_file(name: str, v: Optional[str] = Query(None, max_length=20)):
    """The home page's font and pictures."""
    path = (STATIC / name).resolve()
    if not path.is_relative_to(STATIC) or path.suffix not in STATIC_TYPES or not path.is_file():
        raise HTTPException(status_code=404, detail="Not Found")
    # static_url() puts the content's fingerprint in the address, so a changed file has a new address.
    current = v is not None and static_url(name).endswith(f"?v={v}")
    return FileResponse(path, media_type=STATIC_TYPES[path.suffix], headers={
        "Cache-Control": "public, max-age=31536000, immutable" if current else "public, max-age=3600",
        "X-Content-Type-Options": "nosniff",
    })


@router.get("/privacy", response_class=HTMLResponse)
async def privacy(request: Request, lang: Optional[str] = Query(None, max_length=8)):
    nonce = secrets.token_urlsafe(16)
    return _html(privacy_page(_locale(request, lang), nonce), nonce)


@router.get("/vehicle/find", response_class=HTMLResponse)
@limiter.limit("10/minute;60/hour")
async def find_page(
    request: Request,
    code: Optional[str] = Query(None, max_length=20),
    lang: Optional[str] = Query(None, max_length=8),
    db: AsyncSession = Depends(get_db),
):
    """For people who can't scan the QR: type the sticker's short code, or a plate."""
    locale = _locale(request, lang)
    if code:
        token = await find_token(db, code)
        if token:
            return RedirectResponse(f"/vehicle/{token}?lang={locale}", status_code=303)
    nonce = secrets.token_urlsafe(16)
    return _html(find_page_html(locale, nonce, code), nonce, 404 if code else 200)


@router.get("/vehicle/{token}", response_class=HTMLResponse)
@limiter.limit("60/minute")
async def scan_page(
    request: Request,
    token: str,
    lang: Optional[str] = Query(None, max_length=8),
    db: AsyncSession = Depends(get_db),
):
    locale = _locale(request, lang)
    nonce = secrets.token_urlsafe(16)
    vehicle = await alert_service.find_vehicle(db, token) if _token_looks_valid(token) else None
    if vehicle is None:
        other = "en" if locale == "pt" else "pt"
        printed = _token_looks_valid(token) and await db.scalar(
            select(Sticker.id).where(Sticker.qr_code_token == token, Sticker.cancelled_at.is_(None))
        )
        if printed:
            return _html(inactive_page(locale, nonce, f"/vehicle/{token}?lang={other}"), nonce)
        return _html(not_found_page(locale, nonce, f"/vehicle/{token}?lang={other}"), nonce, 404)
    return _html(vehicle_page(locale, token, vehicle.nickname, vehicle.driver_note, nonce), nonce)


class WebPlateAlertRequest(PlateRequest):
    alert_type: AlertType


class WebAlertRequest(BaseModel):
    alert_type: AlertType
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)

    _round = field_validator("latitude", "longitude")(round_position)

    @field_validator("alert_type", mode="before")
    @classmethod
    def lower(cls, v):
        return v.strip().lower() if isinstance(v, str) else v


async def _web_device(db: AsyncSession, request: Request, locale: str) -> tuple[Device, Optional[str]]:
    """The browser's anonymous device. Returns (device, new cookie value or None)."""
    sid = request.cookies.get(COOKIE)
    new_sid = None
    if not sid or len(sid) < 32 or len(sid) > 64:
        sid = new_sid = secrets.token_urlsafe(32)
    device_hash = hash_device_id(f"web:{sid}")
    device = (await db.execute(select(Device).where(Device.device_id_hash == device_hash))).scalar_one_or_none()
    if device is None:
        device = Device(
            device_id_hash=device_hash,
            anonymous_token=generate_anonymous_token(),
            is_web=True,
            locale=locale,
        )
        db.add(device)
        await db.flush()
    return device, new_sid


def _refused(code: str, status_code: int, detail: str) -> JSONResponse:
    return JSONResponse({"code": code, "detail": detail}, status_code=status_code)


def _cross_site(request: Request) -> bool:
    """Only same-site pages may post here (stops other sites firing alerts from a visitor's browser)."""
    return request.headers.get("sec-fetch-site", "none") not in ("same-origin", "same-site", "none")


def _remember(request: Request, response: Response, new_sid: Optional[str]) -> None:
    if new_sid:
        response.set_cookie(
            COOKIE, new_sid, max_age=COOKIE_MAX_AGE, httponly=True, secure=is_https(request),
            samesite="lax", path="/vehicle",
        )
    response.headers["Cache-Control"] = "no-store"


def is_https(request: Request) -> bool:
    return request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"


@router.post("/vehicle/find/alert")
@limiter.limit("5/hour;20/day")
async def web_plate_alert(request: Request, data: WebPlateAlertRequest, db: AsyncSession = Depends(get_db)):
    """Always the same answer, whether or not the plate is registered."""
    if _cross_site(request):
        return _refused("forbidden", 403, "Cross-site request refused")
    device, new_sid = await _web_device(db, request, _locale(request, None))
    await db.commit()
    await db.refresh(device)
    try:
        alert_service.alert_plate(async_session_maker, device, data.plate, data.alert_type)
        response = JSONResponse({"status": "received"}, status_code=202)
    except alert_service.AlertRefused as refused:
        response = _refused(refused.code, refused.status_code, refused.detail)
    _remember(request, response, new_sid)
    return response


@router.post("/vehicle/{token}/alert")
@limiter.limit("6/hour;3/minute")
async def web_alert(
    request: Request,
    token: str,
    data: WebAlertRequest,
    db: AsyncSession = Depends(get_db),
):
    if _cross_site(request):
        return _refused("forbidden", 403, "Cross-site request refused")

    vehicle = await alert_service.find_vehicle(db, token) if _token_looks_valid(token) else None
    if vehicle is None:
        return _refused("not_found", 404, "Vehicle not found")

    device, new_sid = await _web_device(db, request, _locale(request, None))
    try:
        alert = await alert_service.create_alert(
            db, device, vehicle, data.alert_type, data.latitude, data.longitude, with_status_key=True
        )
    except alert_service.AlertRefused as refused:
        await db.commit()  # keep the device row so its limits count next time
        response = _refused(refused.code, refused.status_code, refused.detail)
    else:
        await alert_service.notify_owner_and_wait(db, async_session_maker, alert)
        response = JSONResponse(
            {"status_key": alert.status_key, "status": alert.status.value, "delivery": alert.delivery},
            status_code=201,
        )

    _remember(request, response, new_sid)
    return response


@router.get("/vehicle/status/{key}")
@limiter.limit("120/minute")
async def web_alert_status(request: Request, key: str, db: AsyncSession = Depends(get_db)):
    """What the owner answered. Only the sender holds the key; nothing about the owner is shown."""
    alert = None
    if 16 <= len(key) <= 64:
        alert = (await db.execute(select(Alert).where(Alert.status_key == key))).scalar_one_or_none()
    if alert is None:
        return JSONResponse({"status": "expired"}, status_code=404, headers={"Cache-Control": "no-store"})
    return JSONResponse(
        {
            "status": alert.status.value,
            "delivery": alert.delivery,
            "acknowledged_at": alert.acknowledged_at.isoformat() if alert.acknowledged_at else None,
            "resolved_at": alert.resolved_at.isoformat() if alert.resolved_at else None,
        },
        headers={"Cache-Control": "no-store"},
    )
