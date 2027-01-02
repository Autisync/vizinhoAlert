"""Turns the rendered pictures into the home page's files. See README.md."""
import glob, os, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image

cards, wide, phone = sys.argv[1:4]
STATIC = Path(__file__).resolve().parents[2] / "backend/app/web/static"
os.makedirs(STATIC / "alerts", exist_ok=True)
for f in glob.glob(f"{cards}/*.png"):
    name = {"alarm": "alarm_triggered"}.get(Path(f).stem, Path(f).stem)
    Image.open(f).convert("RGB").save(STATIC / f"alerts/{name}.webp", quality=78, method=6)

for folder, source, quality in (("wide", wide, 62), ("phone", phone, 62)):
    out = STATIC / "walk" / folder
    os.makedirs(out, exist_ok=True)
    for old in out.glob("*.webp"):
        old.unlink()
    with tempfile.TemporaryDirectory() as tmp:
        # The last picture twice: the filter needs one more than it returns.
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "10", "-i", f"{source}/f_%04d.png", "-vf",
                        "tpad=stop=2:stop_mode=clone,minterpolate=fps=20:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none",
                        "-frames:v", "97", f"{tmp}/%03d.png"], check=True)
        for n in range(1, 98):
            between = f"{source}-between/f_{n:04d}.png"   # close to the car the worked-out ones smear
            real = f"{source}/f_{(n + 1) // 2:04d}.png" if n % 2 else between if os.path.exists(between) else f"{tmp}/{n:03d}.png"
            Image.open(real).convert("RGB").save(out / f"{n:03d}.webp", quality=quality, method=6)
    last = Image.open(f"{source}/f_0049.png").convert("L").point(lambda v: 255 if v > 120 else 0)
    l, t, r, b = last.crop((int(last.width * .35), 0, last.width, last.height)).getbbox() if folder == "wide" else last.getbbox()
    print(folder, sum(f.stat().st_size for f in out.glob("*.webp")) // 1024, "KB; bright area", l, t, r, b, "of", last.size)
share = Image.open(f"{wide}/f_0017.png").convert("RGB")
share.resize((1200, 675)).crop((0, 22, 1200, 652)).save(STATIC / "share.jpg", quality=84)
