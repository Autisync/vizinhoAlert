"""
/admin: the team's page for stickers. Make batches, see which are in use, replace a lost
activation code, cancel a sticker. It never shows who owns a car.

One shared password (ADMIN_PASSWORD); the page doesn't exist without it. The session is a
signed cookie that dies with the password, and every change is a same-origin POST.
"""
import hashlib
import hmac
import logging
import re
import secrets
import tempfile
import uuid
from datetime import datetime, time, timedelta
from pathlib import Path
from typing import Literal

import jwt
from fastapi import APIRouter, Depends, Form, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from sqlalchemy import case, func, or_, select, true
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utcnow
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import get_client_ip, limiter
from app.core.security import generate_code, hash_code, normalize_code
from app.models.alert import Alert
from app.models.sticker import Sticker
from app.models.vehicle import Vehicle
from app.services.short_codes import new_short_code
from app.tools.make_stickers import make_batch
from app.web import admin_page
from app.web.routes import _secure_headers, is_https


log = logging.getLogger("vizinhoalert.admin")

COOKIE = "va_admin"
SESSION_HOURS = 12
MIN_PASSWORD = 16
MAX_BATCH = 100

PAGE_SIZE = 50
# Days are counted where the cars are.
LOCAL_TIME = "Europe/Lisbon"


def _enabled() -> None:
    if len(settings.ADMIN_PASSWORD) < MIN_PASSWORD:
        raise HTTPException(status_code=404, detail="Not Found")


def _same_origin(request: Request) -> None:
    if request.method == "POST" and request.headers.get("sec-fetch-site", "same-origin") != "same-origin":
        raise HTTPException(status_code=403, detail="Cross-site request refused")


router = APIRouter(prefix="/admin", include_in_schema=False, dependencies=[Depends(_enabled), Depends(_same_origin)])


def _password_mark() -> str:
    """Changing the password signs everyone out."""
    return hmac.new(settings.JWT_SECRET_KEY.encode(), settings.ADMIN_PASSWORD.encode(), hashlib.sha256).hexdigest()


def _signed_in(request: Request) -> bool:
    try:
        claims = jwt.decode(
            request.cookies.get(COOKIE, ""), settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["exp"]},
        )
    except jwt.InvalidTokenError:
        return False
    return claims.get("type") == "admin" and hmac.compare_digest(str(claims.get("mark")), _password_mark())


def require_admin(request: Request) -> None:
    if not _signed_in(request):
        raise HTTPException(status_code=303, headers={"Location": "/admin/login"})


def _page(title: str, body: str, status_code: int = 200, signed_in: bool = True, section: str = "") -> HTMLResponse:
    nonce = secrets.token_urlsafe(16)
    return _secure_headers(
        HTMLResponse(admin_page.document(title, body, nonce, signed_in, section), status_code=status_code), nonce
    )


@router.get("/login")
async def login_page(wrong: bool = False):
    return _page("Sign in", admin_page.login(wrong), 401 if wrong else 200, signed_in=False)


@router.post("/login")
@limiter.limit("5/minute;20/hour")
async def login(request: Request, password: str = Form(..., max_length=200)):
    if not hmac.compare_digest(password.encode(), settings.ADMIN_PASSWORD.encode()):
        log.warning("wrong admin password from %s", get_client_ip(request))
        return await login_page(wrong=True)
    log.info("admin signed in from %s", get_client_ip(request))
    token = jwt.encode(
        {"type": "admin", "mark": _password_mark(), "exp": utcnow() + timedelta(hours=SESSION_HOURS)},
        settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM,
    )
    response = RedirectResponse("/admin", status_code=303)
    response.set_cookie(
        COOKIE, token, max_age=SESSION_HOURS * 3600, httponly=True, secure=is_https(request),
        samesite="strict", path="/admin",
    )
    return response


@router.post("/logout")
async def logout():
    response = RedirectResponse("/admin/login", status_code=303)
    response.delete_cookie(COOKIE, path="/admin")
    return response


STATUS_IS = {
    "use": Sticker.vehicle_id.is_not(None),
    "waiting": Sticker.vehicle_id.is_(None) & Sticker.cancelled_at.is_(None),
    "cancelled": Sticker.cancelled_at.is_not(None),
}


def _count(condition):
    return func.count(case((condition, 1)))


async def _batches(db: AsyncSession, limit: int | None = None):
    made = func.min(Sticker.created_at)
    return (await db.execute(
        select(
            Sticker.batch, made, func.count(Sticker.id),
            _count(Sticker.vehicle_id.is_not(None)), _count(Sticker.cancelled_at.is_not(None)),
        ).group_by(Sticker.batch).order_by(made.desc(), Sticker.batch).limit(limit)
    )).all()


@router.get("", dependencies=[Depends(require_admin)])
async def overview(days: Literal["7", "14", "30"] = "30", db: AsyncSession = Depends(get_db)):
    length = int(days)
    today = await db.scalar(select(func.date(func.timezone(LOCAL_TIME, func.now()))))
    dates = [today - timedelta(days=n) for n in reversed(range(length))]

    def midnight(day):
        return func.timezone(LOCAL_TIME, datetime.combine(day, time()))

    in_range = Alert.created_at >= midnight(dates[0])
    sent = Alert.notification_sent_at.is_not(None)
    cars = (await db.execute(select(
        func.count(Vehicle.id), _count(Vehicle.created_at >= midnight(dates[0])),
        _count(Vehicle.is_verified.is_(True)), _count(Vehicle.plate_hash.is_not(None)),
    ))).one()
    alerts = (await db.execute(select(
        func.count(Alert.id), _count(sent),
        _count(or_(Alert.acknowledged_at.is_not(None), Alert.resolved_at.is_not(None))),
        _count(Alert.is_flagged.is_(True)), _count(Alert.via_plate.is_(True)),
    ).where(in_range))).one()
    previous = None
    if length < 30:  # alerts are deleted after 30 days, so there is nothing to compare 30 days with
        previous = await db.scalar(select(func.count(Alert.id)).where(
            Alert.created_at >= midnight(dates[0] - timedelta(days=length)), Alert.created_at < midnight(dates[0]),
        ))
    day = func.date(func.timezone(LOCAL_TIME, Alert.created_at)).label("day")
    found = {d: (ok, total - ok) for d, total, ok in (
        await db.execute(select(day, func.count(Alert.id), _count(sent)).where(in_range).group_by(day))
    )}
    amount = func.count(Alert.id)
    types = [(kind.value, n) for kind, n in await db.execute(
        select(Alert.alert_type, amount).where(in_range).group_by(Alert.alert_type).order_by(amount.desc(), Alert.alert_type)
    )]
    stock = (await db.execute(select(*(_count(where) for where in STATUS_IS.values())))).one()
    return _page("Overview", admin_page.overview(
        length, [(d, *found.get(d, (0, 0))) for d in dates], types, cars, alerts, previous, stock, await _batches(db, 5),
    ), section="/admin")


@router.get("/batches", dependencies=[Depends(require_admin)])
async def batches_page(db: AsyncSession = Depends(get_db)):
    return _page("Batches", admin_page.batches(await _batches(db), MAX_BATCH), section="/admin/batches")


@router.post("/batches", dependencies=[Depends(require_admin)])
@limiter.limit("6/minute")
async def create_batch(
    request: Request,
    name: str = Form(..., min_length=1, max_length=50),
    count: int = Form(..., ge=1, le=MAX_BATCH),
):
    name = name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="The batch needs a name")
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "stickers.pdf"
        await make_batch(count, name, out)
        pdf = out.read_bytes()
    log.info("admin made %d stickers, batch %r", count, name)
    filename = re.sub(r"[^A-Za-z0-9_-]+", "-", name).strip("-") or "batch"
    return Response(pdf, media_type="application/pdf", headers={
        "Content-Disposition": f'attachment; filename="stickers-{filename}.pdf"', "Cache-Control": "no-store",
    })


@router.get("/stickers", dependencies=[Depends(require_admin)])
async def stickers_page(
    q: str = Query("", max_length=50),
    batch: str = Query("", max_length=50),
    status: Literal["", "use", "waiting", "cancelled"] = "",
    page: int = Query(1, ge=1, le=100_000),
    db: AsyncSession = Depends(get_db),
):
    q = q.strip()
    where = [Sticker.batch == batch] if batch else []
    if q:
        code = normalize_code(q)
        where.append(or_(
            Sticker.batch.icontains(q, autoescape=True),
            *([Sticker.short_code.startswith(code, autoescape=True)] if code else []),
        ))
    counts = (await db.execute(select(*(_count(c).label(name) for name, c in STATUS_IS.items())).where(true(), *where))).one()
    rows = (await db.execute(
        select(Sticker).where(true(), *where, *([STATUS_IS[status]] if status else []))
        .order_by(Sticker.created_at.desc(), Sticker.id).limit(PAGE_SIZE).offset((page - 1) * PAGE_SIZE)
    )).scalars().all()
    names = (await db.execute(select(Sticker.batch).distinct().order_by(Sticker.batch))).scalars().all()
    return _page("Stickers", admin_page.stickers(
        rows, dict(counts._mapping), q, batch, status, names, page, PAGE_SIZE,
    ), section="/admin/stickers")


async def _sticker(db: AsyncSession, sticker_id: uuid.UUID) -> Sticker:
    sticker = (
        await db.execute(select(Sticker).where(Sticker.id == sticker_id).with_for_update())
    ).scalar_one_or_none()
    if sticker is None:
        raise HTTPException(status_code=404, detail="Sticker not found")
    return sticker


def _sticker_page(sticker: Sticker, new_code: str = "") -> HTMLResponse:
    return _page(f"Sticker {sticker.short_code}", admin_page.sticker(sticker, new_code), section="/admin/stickers")


@router.get("/stickers/{sticker_id}", dependencies=[Depends(require_admin)])
async def sticker_page(sticker_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    return _sticker_page(await _sticker(db, sticker_id))


@router.post("/stickers/{sticker_id}/code", dependencies=[Depends(require_admin)])
async def new_activation_code(sticker_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    sticker = await _sticker(db, sticker_id)
    if sticker.cancelled_at or sticker.vehicle_id:
        raise HTTPException(status_code=409, detail="Only a sticker that isn't in use can get a new code")
    code = generate_code()
    sticker.activation_code_hash = hash_code(code)
    await db.commit()
    log.info("admin replaced the activation code of sticker %s", sticker.short_code)
    await db.refresh(sticker)
    return _sticker_page(sticker, code)


@router.post("/stickers/{sticker_id}/cancel", dependencies=[Depends(require_admin)])
async def cancel_sticker(sticker_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    sticker = await _sticker(db, sticker_id)
    if not sticker.cancelled_at:
        vehicle = await db.get(Vehicle, sticker.vehicle_id) if sticker.vehicle_id else None
        if vehicle is not None:
            # The car lives on with a fresh QR; whoever has the old sticker has nothing.
            vehicle.qr_code_token = secrets.token_urlsafe(32)
            vehicle.short_code = await new_short_code(db)
            vehicle.is_verified = False
            vehicle.plate_hash = None
        sticker.vehicle_id = None
        sticker.cancelled_at = utcnow()
        await db.commit()
        log.info("admin cancelled sticker %s", sticker.short_code)
    return RedirectResponse(f"/admin/stickers/{sticker_id}", status_code=303)
