"""The short code people type when they can't scan a sticker's QR."""
from typing import Optional

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import SHORT_CODE_LENGTH, generate_short_code, normalize_code
from app.models.sticker import Sticker
from app.models.vehicle import Vehicle


async def new_short_code(db: AsyncSession) -> str:
    while True:
        code = generate_short_code()
        taken = await db.scalar(
            select(
                or_(
                    select(Vehicle.id).where(Vehicle.short_code == code).exists(),
                    select(Sticker.id).where(Sticker.short_code == code).exists(),
                )
            )
        )
        if not taken:
            return code


async def find_token(db: AsyncSession, typed: str) -> Optional[str]:
    """The QR token behind a short code, for an active car or a sticker not activated yet."""
    code = normalize_code(typed)
    if len(code) != SHORT_CODE_LENGTH:
        return None
    token = await db.scalar(
        select(Vehicle.qr_code_token).where(Vehicle.short_code == code, Vehicle.is_active.is_(True))
    )
    return token or await db.scalar(
        select(Sticker.qr_code_token).where(Sticker.short_code == code, Sticker.cancelled_at.is_(None))
    )
