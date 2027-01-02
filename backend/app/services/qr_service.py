"""
The printable sticker: the vehicle's QR code framed with the brand and a two-line
bilingual call to action, so a passer-by knows what it is and that no app is needed.
"""
import base64
import io
from functools import lru_cache
from pathlib import Path
from typing import Tuple

import qrcode
from PIL import Image, ImageDraw, ImageFont

from app.core.config import settings

INK = "#1a1d23"
PAPER = "#ffffff"
ACCENT = "#00b8dc"  # a little darker than the app's cyan so it prints well
W, H = 800, 1060


FONTS = Path(__file__).resolve().parents[1] / "assets" / "fonts"  # Inter, SIL OFL 1.1


@lru_cache(maxsize=16)
def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / ("Inter-Bold.otf" if bold else "Inter-Regular.otf")), size)


def _centered(draw: ImageDraw.ImageDraw, y: int, text: str, font, fill: str) -> None:
    left, _, right, _ = draw.textbbox((0, 0), text, font=font)
    draw.text(((W - (right - left)) / 2, y), text, font=font, fill=fill)


def _logo(draw: ImageDraw.ImageDraw, cx: int, cy: int) -> None:
    """The app icon: two alert waves over a car front."""
    draw.arc((cx - 34, cy - 40, cx + 34, cy + 28), 205, 335, fill=ACCENT, width=7)
    draw.arc((cx - 19, cy - 22, cx + 19, cy + 16), 205, 335, fill=ACCENT, width=7)
    draw.rounded_rectangle((cx - 34, cy + 6, cx + 34, cy + 32), radius=8, fill=PAPER)
    draw.polygon([(cx - 26, cy + 6), (cx - 18, cy - 6), (cx + 18, cy - 6), (cx + 26, cy + 6)], fill=PAPER)
    draw.ellipse((cx - 26, cy + 14, cx - 16, cy + 24), fill="#ff9500")
    draw.ellipse((cx + 16, cy + 14, cx + 26, cy + 24), fill="#ff9500")


def sticker_image(qr_token: str, short_code: str) -> Image.Image:
    """The printable sticker, W x H pixels."""
    qr_url = f"{settings.QR_CODE_BASE_URL}/{qr_token}"

    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_Q, border=2)
    qr.add_data(qr_url)
    qr.make(fit=True)
    # Whole pixels per module (no resampling), so every module prints the same size.
    qr.box_size = 620 // (qr.modules_count + 2 * qr.border)
    code = qr.make_image(fill_color=INK, back_color=PAPER).convert("RGB")

    sticker = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(sticker)

    # Header band with the brand
    draw.rounded_rectangle((0, 0, W, 150), radius=0, fill=INK)
    _logo(draw, 92, 80)
    draw.text((150, 40), "VizinhoAlert", font=_font(56, bold=True), fill=PAPER)

    sticker.paste(code, ((W - code.width) // 2, 180 + (620 - code.height) // 2))

    _centered(draw, 800, "Viu algum problema? Leia o código.", _font(36, bold=True), INK)
    _centered(draw, 846, "Something wrong? Scan to alert the owner.", _font(29), INK)
    # Large, to be read from a distance and typed in.
    _centered(draw, 886, f"{short_code[:3]} {short_code[3:]}", _font(108, bold=True), INK)
    _centered(draw, 1014, "Longe? · Too far? · vizinhoalert.eu", _font(28), ACCENT)

    return sticker


@lru_cache(maxsize=512)
def generate_qr_code(qr_token: str, short_code: str) -> Tuple[str, str]:
    """
    Returns (qr_url, data URL of the sticker PNG). Cached: the sticker never changes
    for a token and its short code.
    """
    qr_url = f"{settings.QR_CODE_BASE_URL}/{qr_token}"
    sticker = sticker_image(qr_token, short_code)
    buffer = io.BytesIO()
    sticker.save(buffer, format="PNG", optimize=True)
    return qr_url, "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")
