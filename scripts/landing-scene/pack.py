"""Turns the rendered pictures into the home page's files. See README.md."""
import glob, io, json, os, sys
from pathlib import Path
from PIL import Image

cards, wide, phone = sys.argv[1:4]
STATIC = Path(__file__).resolve().parents[2] / "backend/app/web/static"
os.makedirs(STATIC / "alerts", exist_ok=True)
os.makedirs(STATIC / "walk", exist_ok=True)


def avif(picture, quality) -> bytes:
    data = io.BytesIO()
    picture.save(data, "AVIF", quality=quality, speed=3)
    return data.getvalue()


for f in glob.glob(f"{cards}/*.png"):
    name = {"alarm": "alarm_triggered"}.get(Path(f).stem, Path(f).stem)
    picture = Image.open(f).convert("RGB")
    picture.save(STATIC / f"alerts/{name}.webp", quality=78, method=6)
    (STATIC / f"alerts/{name}.avif").write_bytes(avif(picture, 50))

# The walk is 97 steps long. Every second one is enough until the car is close; the page moves between them.
STEPS = [n for n in range(1, 98) if n % 2 or n > 60]
ORDER = []                      # a few spread over the whole walk first, so it works early
for gap in (12, 6, 3, 1):
    ORDER += [i for i in [*range(0, len(STEPS), gap), len(STEPS) - 1] if i not in ORDER]

for name, source in (("wide", wide), ("phone", phone)):
    track = json.load(open(f"{source}/track.json"))
    pictures = {n: Image.open(f"{source}/f_{n:04d}.png").convert("RGB") for n in STEPS}
    pictures[1].save(STATIC / f"walk/{name}.webp", quality=62, method=6)
    (STATIC / f"walk/{name}.avif").write_bytes(avif(pictures[1], 45))
    data = {i: avif(pictures[STEPS[i]], 40) for i in ORDER}
    # One file: the length of the description, the description, then the pictures in ORDER.
    about = json.dumps({"at": [(n - 1) / 96 for n in STEPS], "order": ORDER, "size": [len(data[i]) for i in ORDER],
                        "code": [track[n - 1] for n in STEPS]}, separators=(",", ":")).encode()
    packed = len(about).to_bytes(4, "little") + about + b"".join(data[i] for i in ORDER)
    (STATIC / f"walk/{name}.bin").write_bytes(packed)
    print(name, len(STEPS), "pictures,", len(packed) // 1024, "KB")
share = Image.open(f"{wide}/f_0033.png").convert("RGB")
share.resize((1200, 675)).crop((0, 22, 1200, 652)).save(STATIC / "share.jpg", quality=84)
