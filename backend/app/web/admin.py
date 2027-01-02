"""
/admin: the team's page for stickers. Make batches, see which are in use, replace a lost
activation code, cancel a sticker. It never shows who owns a car.

One shared password (ADMIN_PASSWORD); the page doesn't exist without it. The session is a
signed cookie that dies with the password, and every change is a same-origin POST.
"""
import hashlib
import hmac
import re
import secrets
import tempfile
import uuid
from datetime import timedelta
from pathlib import Path
from typing import Optional
from urllib.parse import quote

import jwt
from fastapi import APIRouter, Depends, Form, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utcnow
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.core.security import generate_code, hash_code, normalize_code
from app.models.alert import Alert
from app.models.sticker import Sticker
from app.models.vehicle import Vehicle
from app.services.short_codes import new_short_code
from app.tools.make_stickers import make_batch
from app.web.page import CSS, LOGO, _e
from app.web.routes import _secure_headers, is_https


COOKIE = "va_admin"
SESSION_HOURS = 12
MIN_PASSWORD = 16
MAX_BATCH = 100

ADMIN_CSS = """
main{max-width:880px}table{width:100%;border-collapse:collapse;font-size:15px}th,td{text-align:left;padding:10px 8px;border-bottom:1px solid var(--line)}
th{color:var(--muted);font-weight:500}td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}a{color:var(--info)}.scroll{overflow-x:auto}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:16px 0}.stats div{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 14px;color:var(--muted);font-size:14px}.stats b{display:block;color:var(--fg);font-size:24px}
form.row{display:flex;flex-wrap:wrap;gap:10px;align-items:end;margin:8px 0}form.row label{display:grid;gap:6px;color:var(--muted);font-size:14px;flex:1;min-width:140px}
input.text{text-transform:none;letter-spacing:0;font-size:16px;font-weight:400}button.danger{background:var(--urgent);color:#fff}
.big{font:700 28px/1.3 ui-monospace,monospace;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px;margin:12px 0}
"""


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


def _page(title: str, body: str, status_code: int = 200, signed_in: bool = True) -> HTMLResponse:
    nonce = secrets.token_urlsafe(16)
    out = '<form method="post" action="/admin/logout"><button class="go">Sign out</button></form>' if signed_in else ""
    return _secure_headers(HTMLResponse(
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">'
        f'<title>{_e(title)} · VizinhoAlert admin</title><style nonce="{nonce}">{CSS}{ADMIN_CSS}</style></head><body><main>'
        f'<header>{LOGO}<span class="brand"><a href="/admin">VizinhoAlert admin</a></span></header>'
        f'<h1>{_e(title)}</h1>{body}<footer>{out}</footer></main></body></html>',
        status_code=status_code,
    ), nonce)


@router.get("/login")
async def login_page(wrong: bool = False):
    error = '<div class="msg" role="alert">That password isn\'t right.</div>' if wrong else ""
    return _page("Sign in", (
        f'{error}<form class="row" method="post" action="/admin/login"><label>Password'
        '<input class="text" type="password" name="password" required autocomplete="current-password"></label>'
        '<button class="go">Sign in</button></form>'
    ), 401 if wrong else 200, signed_in=False)


@router.post("/login")
@limiter.limit("5/minute;20/hour")
async def login(request: Request, password: str = Form(..., max_length=200)):
    if not hmac.compare_digest(password.encode(), settings.ADMIN_PASSWORD.encode()):
        return await login_page(wrong=True)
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


def _count(condition):
    return func.count(case((condition, 1)))


@router.get("", dependencies=[Depends(require_admin)])
async def overview(
    code: Optional[str] = Query(None, max_length=20),
    db: AsyncSession = Depends(get_db),
):
    missing = ""
    if code:
        sticker_id = await db.scalar(select(Sticker.id).where(Sticker.short_code == normalize_code(code)))
        if sticker_id:
            return RedirectResponse(f"/admin/stickers/{sticker_id}", status_code=303)
        missing = '<div class="msg" role="alert">No pre-printed sticker has that code.</div>'

    cars, verified, plates = (await db.execute(
        select(func.count(Vehicle.id), _count(Vehicle.is_verified.is_(True)), _count(Vehicle.plate_hash.is_not(None)))
    )).one()
    alerts, reached = (await db.execute(
        select(func.count(Alert.id), func.count(Alert.notification_sent_at))
        .where(Alert.created_at > utcnow() - timedelta(days=30))
    )).one()
    batches = (await db.execute(
        select(
            Sticker.batch, func.min(Sticker.created_at), func.count(Sticker.id),
            _count(Sticker.vehicle_id.is_not(None)), _count(Sticker.cancelled_at.is_not(None)),
        ).group_by(Sticker.batch).order_by(func.min(Sticker.created_at).desc())
    )).all()
    rows = "".join(
        f'<tr><td><a href="/admin/batch?name={quote(name, safe="")}">{_e(name)}</a></td><td>{made:%d %b %Y}</td>'
        f'<td class="n">{total}</td><td class="n">{active}</td><td class="n">{cancelled}</td></tr>'
        for name, made, total, active, cancelled in batches
    )
    table = (
        '<div class="scroll"><table><tr><th>Batch</th><th>Made</th><th class="n">Stickers</th><th class="n">In use</th>'
        f'<th class="n">Cancelled</th></tr>{rows}</table></div>' if rows else '<p class="hint">No batches yet.</p>'
    )
    return _page("Stickers", (
        f'<div class="stats"><div><b>{cars}</b>cars</div><div><b>{verified}</b>with a verified sticker</div>'
        f'<div><b>{plates}</b>with a plate added</div><div><b>{alerts}</b>alerts in 30 days</div>'
        f'<div><b>{reached}</b>of those reached the owner</div></div>'
        '<h2>Make a batch</h2><p class="hint">Downloads a PDF with the stickers and their activation codes. The codes are '
        'only in that file, so keep it until every sticker is handed out. Reload this page afterwards.</p>'
        '<form class="row" method="post" action="/admin/batches"><label>Name, such as the car park'
        '<input class="text" name="name" required maxlength="50"></label><label>How many'
        f'<input class="text" name="count" type="number" min="1" max="{MAX_BATCH}" value="40" required></label>'
        f'<button class="go">Make PDF</button></form><h2>Batches</h2>{table}'
        '<h2>Find a sticker</h2><form class="row" method="get" action="/admin"><label>Code printed on it'
        f'<input class="text" name="code" required maxlength="20"></label><button class="go">Find</button></form>{missing}'
    ))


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
    filename = re.sub(r"[^A-Za-z0-9_-]+", "-", name).strip("-") or "batch"
    return Response(pdf, media_type="application/pdf", headers={
        "Content-Disposition": f'attachment; filename="stickers-{filename}.pdf"', "Cache-Control": "no-store",
    })


def _status(sticker: Sticker) -> str:
    if sticker.cancelled_at:
        return f"Cancelled {sticker.cancelled_at:%d %b %Y}"
    if sticker.vehicle_id:
        return f"In use since {sticker.activated_at:%d %b %Y}"
    return "Not activated"


@router.get("/batch", dependencies=[Depends(require_admin)])
async def batch_page(name: str = Query(..., max_length=50), db: AsyncSession = Depends(get_db)):
    stickers = (
        await db.execute(select(Sticker).where(Sticker.batch == name).order_by(Sticker.short_code))
    ).scalars().all()
    if not stickers:
        raise HTTPException(status_code=404, detail="Batch not found")
    rows = "".join(
        f'<tr><td><a href="/admin/stickers/{s.id}">{_e(s.short_code)}</a></td><td>{_status(s)}</td></tr>' for s in stickers
    )
    return _page(name, f'<div class="scroll"><table><tr><th>Sticker</th><th>Status</th></tr>{rows}</table></div>')


async def _sticker(db: AsyncSession, sticker_id: uuid.UUID) -> Sticker:
    sticker = (
        await db.execute(select(Sticker).where(Sticker.id == sticker_id).with_for_update())
    ).scalar_one_or_none()
    if sticker is None:
        raise HTTPException(status_code=404, detail="Sticker not found")
    return sticker


def _sticker_page(sticker: Sticker, notice: str = "") -> HTMLResponse:
    actions = ""
    if not sticker.cancelled_at:
        if not sticker.vehicle_id:
            actions += (
                '<h2>Lost activation code</h2><p class="hint">Makes a new code. The old one stops working.</p>'
                f'<form method="post" action="/admin/stickers/{sticker.id}/code"><button class="go">New activation code</button></form>'
            )
        effect = (
            "The sticker on the car stops working. The owner keeps the car in the app, without the verified mark or plate, "
            "and can print a sticker at home or activate a new one as another car."
            if sticker.vehicle_id else "Nobody will be able to activate it."
        )
        actions += (
            f'<h2>Lost or stolen sticker</h2><p class="hint">{effect} This can\'t be undone.</p>'
            f'<form method="post" action="/admin/stickers/{sticker.id}/cancel"><label class="loc"><input type="checkbox" required> '
            'I want to cancel this sticker</label><button class="go danger">Cancel sticker</button></form>'
        )
    return _page(f"Sticker {sticker.short_code}", (
        f'{notice}<p class="lead">{_status(sticker)} · batch <a href="/admin/batch?name={quote(sticker.batch, safe="")}">{_e(sticker.batch)}</a></p>{actions}'
    ))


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
    await db.refresh(sticker)
    return _sticker_page(sticker, f'<p>New activation code. Write it down now, it isn\'t shown again.</p><div class="big">{code}</div>')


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
    return RedirectResponse(f"/admin/stickers/{sticker_id}", status_code=303)
