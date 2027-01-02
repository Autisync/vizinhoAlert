"""
/app: the owner app for browsers, built from the same code as the phone app by
`npm run build:web` into backend/webapp. Any address that isn't a file gets index.html,
and the app itself shows the right screen.
"""
import gzip
import mimetypes
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse, Response

FOLDER = Path(__file__).resolve().parents[2] / "webapp"
TYPES = {".webmanifest": "application/manifest+json", ".ttf": "font/ttf", ".js": "text/javascript", ".woff2": "font/woff2"}
CSP = (
    # React Native's browser version writes its styles into the page, hence unsafe-inline for styles only.
    "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
    "font-src 'self'; connect-src 'self'; manifest-src 'self'; worker-src 'self'; media-src 'self' blob:; "
    "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)

router = APIRouter(prefix="/app", include_in_schema=False)


@dataclass(frozen=True)
class File:
    body: bytes
    zipped: bytes | None
    brotli: bytes | None
    media_type: str
    forever: bool  # the name changes with the content


@lru_cache(maxsize=1)
def files() -> dict[str, File]:
    """Everything in the folder, read once. Only these names can be served."""
    found = {}
    for path in FOLDER.rglob("*") if FOLDER.is_dir() else ():
        name = path.relative_to(FOLDER).as_posix()
        if not path.is_file() or name == "SOURCE" or path.suffix == ".br":
            continue
        body = path.read_bytes()
        small = gzip.compress(body, 9) if path.suffix in (".js", ".css", ".html", ".ttf", ".webmanifest") else None
        brotli = path.with_name(path.name + ".br")   # made by scripts/build-web.sh
        found[name] = File(
            body, small, small and brotli.read_bytes() if brotli.is_file() else None, TYPES.get(path.suffix) or mimetypes.guess_type(name)[0] or "application/octet-stream",
            name.startswith(("_expo/static/", "assets/", "fonts/")),
        )
    return found


def _send(request: Request, file: File) -> Response:
    accepted = {part.split(";")[0].strip() for part in request.headers.get("accept-encoding", "").split(",")}
    encoding, body = next(((name, data) for name, data in (("br", file.brotli), ("gzip", file.zipped)) if data and name in accepted), (None, file.body))
    headers = {
        "Cache-Control": "public, max-age=31536000, immutable" if file.forever else "no-cache",
        "Content-Security-Policy": CSP,
        "Permissions-Policy": "camera=(self), geolocation=(self), microphone=()",
        "Referrer-Policy": "no-referrer",
        "Vary": "Accept-Encoding",
        "X-Content-Type-Options": "nosniff",
    }
    if encoding:
        headers["Content-Encoding"] = encoding
    return Response(body, media_type=file.media_type, headers=headers)


@lru_cache(maxsize=1)
def app_script() -> str:
    """The address of the app's main script, for the home page to fetch ahead."""
    return next((f"/app/{name}" for name in files() if name.startswith("_expo/static/js/web/entry-")), "")


@router.get("")
async def add_slash(request: Request):
    """The service worker and the installed app only cover addresses that start with /app/."""
    return RedirectResponse("/app/" + (f"?{request.url.query}" if request.url.query else ""), status_code=307)


@router.get("/{name:path}")
async def web_app(request: Request, name: str):
    file = files().get(name)
    if file is None:
        if "." in name.rsplit("/", 1)[-1] or "index.html" not in files():
            raise HTTPException(status_code=404, detail="Not Found")
        file = files()["index.html"]
    return _send(request, file)
