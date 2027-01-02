"""Pictures used by scene.py: the real sticker (its QR opens the home page) and an azulejo tile. Run from backend/."""
import math, sys
from unittest.mock import patch
from PIL import Image, ImageDraw
from app.core.config import settings
from app.services.qr_service import sticker_image

out = sys.argv[1]
with patch.object(settings, "QR_CODE_BASE_URL", "https://vizinhoalert.eu"):
    sticker_image("", "K7M4QX").save(f"{out}/sticker.png")

S = 512
tile = Image.new("RGB", (S, S), "#e9e6da")
d = ImageDraw.Draw(tile)
blue, deep = "#2f5f9e", "#1d3f75"
for cx, cy in ((0, 0), (S, 0), (0, S), (S, S)):
    d.ellipse((cx - 190, cy - 190, cx + 190, cy + 190), fill=blue)
    d.ellipse((cx - 150, cy - 150, cx + 150, cy + 150), fill="#e9e6da")
    d.ellipse((cx - 84, cy - 84, cx + 84, cy + 84), fill=deep)
for k in range(8):
    a = k * math.pi / 4
    x, y = S / 2 + 78 * math.cos(a), S / 2 + 78 * math.sin(a)
    r = 40 if k % 2 == 0 else 26
    d.ellipse((x - r, y - r, x + r, y + r), fill=blue if k % 2 == 0 else deep)
d.ellipse((S / 2 - 34, S / 2 - 34, S / 2 + 34, S / 2 + 34), fill="#d9a441")
d.rectangle((0, 0, S - 1, S - 1), outline="#b9b5a6", width=5)
tile.save(f"{out}/tile.png")
