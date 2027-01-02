"""
Make a batch of pre-printed stickers (the admin page at /admin does the same):

    python -m app.tools.make_stickers --count 40 --batch garage-1 --out /tmp/stickers.pdf

Writes an A4 PDF with four stickers a page, each above a slip with its activation code.
Hand the slip to the car's owner and never stick it on the car. The codes exist only in
the PDF (the database keeps hashes), so keep the file until the batch is handed out.
"""
import argparse
import asyncio
import os
import secrets
from pathlib import Path
from typing import Iterator

from PIL import Image, ImageDraw

from app.core.database import async_session_maker, engine, init_db
from app.core.security import generate_code, hash_code
from app.models import Sticker
from app.services.qr_service import H, INK, W, _font, sticker_image
from app.services.short_codes import new_short_code

DPI = 220
PAGE = (1819, 2573)  # A4 at 220 dpi, so sticker pixels are printed without resampling
SLIP_H = 180


def _cell(token: str, short_code: str, code: str) -> Image.Image:
    cell = Image.new("RGB", (W, H + SLIP_H), "#ffffff")
    cell.paste(sticker_image(token, short_code), (0, 0))
    draw = ImageDraw.Draw(cell)
    for x in range(0, W, 24):  # cut line
        draw.line((x, H + 2, x + 12, H + 2), fill="#9aa0ab", width=2)
    draw.text((20, H + 18), "Código de ativação · Activation code", font=_font(26), fill=INK)
    draw.text((20, H + 54), code, font=_font(52, bold=True), fill=INK)
    draw.text((20, H + 124), "Guarde em privado. Não cole no carro. · Keep private.", font=_font(24), fill=INK)
    draw.rectangle((0, 0, W - 1, H + SLIP_H - 1), outline="#d6d8dc")
    return cell


def build_pages(items: list[tuple[str, str, str]]) -> Iterator[Image.Image]:
    gap_x, gap_y = (PAGE[0] - 2 * W) // 3, (PAGE[1] - 2 * (H + SLIP_H)) // 3
    for start in range(0, len(items), 4):
        page = Image.new("RGB", PAGE, "#ffffff")
        for i, item in enumerate(items[start:start + 4]):
            col, row = i % 2, i // 2
            page.paste(_cell(*item), (gap_x + col * (W + gap_x), gap_y + row * (H + SLIP_H + gap_y)))
        yield page


def _write_pdf(items: list[tuple[str, str, str]], out: Path) -> None:
    # A page is 14 MB in memory, so add them one at a time.
    for n, page in enumerate(build_pages(items)):
        page.save(out, format="PDF", resolution=DPI, append=n > 0)


async def make_batch(count: int, batch: str, out: Path) -> None:
    async with async_session_maker() as db:
        items = [(secrets.token_urlsafe(32), await new_short_code(db), generate_code()) for _ in range(count)]
    # Write the file first: a batch in the database without its codes would be useless.
    # Owner-only, because it holds the codes; never overwrites an earlier batch.
    os.close(os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
    try:
        await asyncio.to_thread(_write_pdf, items, out)  # the admin page runs this inside the API
        async with async_session_maker() as db:
            db.add_all(
                Sticker(qr_code_token=token, short_code=short, activation_code_hash=hash_code(code), batch=batch)
                for token, short, code in items
            )
            await db.commit()
    except BaseException:
        out.unlink()  # unfinished, or the database doesn't know these stickers
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description="Make a batch of pre-printed stickers.")
    parser.add_argument("--count", type=int, required=True)
    parser.add_argument("--batch", required=True, help="a label such as the site's name")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if not 1 <= args.count <= 400 or not 1 <= len(args.batch) <= 50:
        parser.error("--count must be 1 to 400 and --batch 1 to 50 characters")

    async def run():
        await init_db()
        await make_batch(args.count, args.batch, args.out)
        await engine.dispose()

    asyncio.run(run())
    print(f"{args.count} stickers written to {args.out}")


if __name__ == "__main__":
    main()
