"""Files in app/web/static and their addresses."""
import hashlib
from functools import lru_cache
from pathlib import Path

STATIC = Path(__file__).resolve().parent / "static"
STATIC_TYPES = {
    ".woff2": "font/woff2", ".webp": "image/webp", ".avif": "image/avif", ".jpg": "image/jpeg",
    ".bin": "image/avif",  # pictures packed together; this type also stops them being zipped again
}


@lru_cache(maxsize=None)
def static_url(name: str) -> str:
    """The file's address with a fingerprint of its content, so browsers can keep it for good."""
    return f"/static/{name}?v={hashlib.sha256((STATIC / name).read_bytes()).hexdigest()[:10]}"
