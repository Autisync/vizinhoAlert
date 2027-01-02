"""
Draws the VizinhoAlert logo and every icon made from it. Change the shapes here, then run:
  pip install fonttools && python scripts/brand/build.py      (needs Node with Playwright to make the PNGs)
"""
import json, re, subprocess, tempfile
from pathlib import Path
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[2]
BRAND = ROOT / "brand"
INK, PAPER, CYAN, AMBER = "#1a1d23", "#f4f1ea", "#00d4ff", "#ff9500"
CYAN_ON_LIGHT = "#0092b8"


def mark(car=PAPER, wave=CYAN, lamp=AMBER, hole=None) -> str:
    """A car seen from the front, with a V for Vizinho in its windscreen, under one alert wave. 64 x 64."""
    body = ("M12 48V41.300a6.4 6.4 0 0 1 4.3-6C18 24.8 23.2 19 32 19s14 5.8 15.7 16.300a6.4 6.4 0 0 1 4.3 6V48a5 5 0 0 1-3 4.6"
            "V55.400a2.6 2.6 0 0 1-2.6 2.600h-3.300a2.6 2.6 0 0 1-2.6-2.600V53h-17V55.400a2.6 2.6 0 0 1-2.6 2.600h-3.300a2.6 2.6 0 0 1-2.6-2.600V52.600A5 5 0 0 1 12 48z")
    screen = "M21.4 34.800L32 44.6 42.6 34.800C41.6 27.6 38 24.3 32 24.300S22.4 27.6 21.4 34.800z"
    lamps = "".join(f"M{x} 43.300a4 4 0 1 0 8 0a4 4 0 1 0-8 0z" for x in (16, 40))
    holes = screen if lamp else screen + lamps          # one colour: the lamps are holes too
    out = (f'<path fill="{car}" fill-rule="evenodd" d="{body}{holes}"/>'
            + (f'<path fill="{lamp}" d="{lamps}"/>' if lamp else "")
            + f'<path fill="none" stroke="{wave}" stroke-width="5" stroke-linecap="round" d="M14 16.500a22.5 22.5 0 0 1 36 0"/>')
    return re.sub(r"(\.\d*?[1-9])0+(?=\D)", r"\1", out)


def words(first: str, second: str, x: float, base: float, size: float) -> tuple[str, float]:
    """VizinhoAlert as outlines, so nobody needs the font."""
    font = TTFont(ROOT / "node_modules/@expo-google-fonts/space-grotesk/700Bold/SpaceGrotesk_700Bold.ttf")
    glyphs, names, k = font.getGlyphSet(), font.getBestCmap(), size / font["head"].unitsPerEm
    out = ""
    for text, color in (("Vizinho", first), ("Alert", second)):
        pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
        for c in text:
            g = glyphs[names[ord(c)]]
            g.draw(TransformPen(pen, (k, 0, 0, -k, x, base)))
            x += g.width * k - .022 * size
        out += f'<path fill="{color}" d="{pen.getCommands()}"/>'
    return out, x


def svg(w, h, body, extra="", left=0):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{left:g} 0 {w:g} {h:g}"{extra}>{body}</svg>\n'


def placed(scale: float, dy: float = 0, **colors) -> str:
    """The mark centred in a 64 x 64 tile. Its own middle is (32, 32.6)."""
    return f'<g transform="translate({32 - 32 * scale:g} {32 - 32.6 * scale + dy:g}) scale({scale:g})">{mark(**colors)}</g>'


def tile(scale, radius=0):
    return svg(64, 64, f'<rect width="64" height="64" rx="{radius}" fill="{INK}"/>' + placed(scale))


def lockup(car, wave, first, second):
    text, end = words(first, second, 62, 46, 38)
    return svg(round(end) - 10, 64, mark(car, wave) + text, left=10)


dark, light = (PAPER, CYAN, PAPER, CYAN), (INK, CYAN_ON_LIGHT, INK, CYAN_ON_LIGHT)
files = {
    BRAND / "logo-for-dark.svg": lockup(*dark),
    BRAND / "logo-for-light.svg": lockup(*light),
    BRAND / "symbol-for-dark.svg": svg(64, 64, mark()),
    BRAND / "symbol-for-light.svg": svg(64, 64, mark(INK, CYAN_ON_LIGHT)),
    BRAND / "symbol-white.svg": svg(64, 64, mark("#fff", "#fff", None)),
    BRAND / "symbol-black.svg": svg(64, 64, mark("#000", "#000", None)),
    BRAND / "app-icon.svg": tile(.84, 14.4),
    ROOT / "public/favicon.svg": tile(.98, 14),
}
BRAND.mkdir(exist_ok=True)
for path, text in files.items():
    path.write_text(text)
(ROOT / "backend/app/web/brand.py").write_text(
    '"""The logo for server-made pages. Written by scripts/brand/build.py; change it there."""\n'
    f"SYMBOL = {svg(64, 64, mark(), chr(32) + 'width=\"40\" height=\"40\" aria-hidden=\"true\"').strip()!r}\n"
    f"TILE = {tile(.84, 14).strip().replace('<svg ', '<svg width=\"40\" height=\"40\" aria-hidden=\"true\" ')!r}\n"
    f"LOGO = {files[BRAND / 'logo-for-dark.svg'].strip().replace('<svg ', '<svg class=\"logo\" role=\"img\" aria-label=\"VizinhoAlert\" ')!r}\n")

clear = lambda s, **c: svg(64, 64, placed(s, **c))
# The same shapes for the app's own logo, and the page it shows while loading.
paths = re.findall(r'd="([^"]+)"', files[BRAND / "logo-for-dark.svg"])
(ROOT / "components/logoPaths.ts").write_text(
    "// Written by scripts/brand/build.py; change the logo there.\n"
    "export const LOGO_BOX = [%s];\n" % re.search(r'viewBox="([^"]+)"', files[BRAND / "logo-for-dark.svg"])[1].replace(" ", ", ")
    + "".join(f"export const {name} =\n  {json.dumps(d)};\n" for name, d in zip(("CAR", "LAMPS", "WAVE", "VIZINHO", "ALERT"), paths)))
page = ROOT / "public/index.html"
page.write_text(re.sub(r'(<div id="boot">).*?(</div>)', lambda m: m[1] + svg(64, 64, mark(), ' width="88" height="88" role="img" aria-label="VizinhoAlert"').strip() + m[2], page.read_text()))
png = [  # (picture, width, file)
    (tile(.80), 1024, "assets/images/icon.png"),
    (clear(.52), 1024, "assets/images/adaptive-icon.png"),       # Android crops to the middle two thirds
    (clear(.52, car="#fff", wave="#fff", lamp=None), 1024, "assets/images/monochrome-icon.png"),
    (clear(.90), 1024, "assets/images/splash-icon.png"),
    (tile(.98, 14), 64, "assets/images/favicon.png"),
    (tile(.80), 180, "public/icon-180.png"),
    (tile(.84, 14.4), 192, "public/icon-192.png"),
    (tile(.84, 14.4), 512, "public/icon-512.png"),
    (tile(.64), 512, "public/icon-maskable-512.png"),
    (clear(.96, car="#fff", wave="#fff", lamp=None), 96, "public/badge-96.png"),
    (files[BRAND / "logo-for-dark.svg"], 1100, "backend/app/assets/logo.png"),   # the sticker's heading
    (tile(.84, 14.4), 1024, "brand/app-icon.png"),
    (files[BRAND / "logo-for-dark.svg"], 1600, "brand/logo-for-dark.png"),
    (files[BRAND / "logo-for-light.svg"], 1600, "brand/logo-for-light.png"),
]
JS = """
const {chromium}=require('playwright');const jobs=require(process.argv[2]);
(async()=>{const b=await chromium.launch(),p=await b.newPage();
for(const [svg,w,file] of jobs){const [,,vw,vh]=svg.match(/viewBox="([^"]+)"/)[1].split(' ').map(Number);const h=Math.round(w*vh/vw);
await p.setViewportSize({width:w,height:h});await p.setContent('<style>*{margin:0}svg{display:block;width:'+w+'px;height:'+h+'px}</style>'+svg);
await p.screenshot({path:file,omitBackground:true})}
await b.close()})()
"""
with tempfile.TemporaryDirectory() as tmp:
    (Path(tmp) / "jobs.json").write_text(json.dumps([[s, w, str(ROOT / f)] for s, w, f in png]))
    (Path(tmp) / "make.js").write_text(JS)
    subprocess.run(["node", f"{tmp}/make.js", f"{tmp}/jobs.json"], check=True)
print("drawn", len(files) + len(png) + 1, "files")
