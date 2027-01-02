"""A fingerprint of everything the web app is built from. The backend tests compare it with the built copy."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = ["app.json", "app.config.js", "babel.config.js", "global.css", "metro.config.js", "package-lock.json",
         "tailwind.config.js", "scripts/build-web.sh"]
FOLDERS = ["app", "assets", "components", "lib", "public", "types"]


def source_hash() -> str:
    digest = hashlib.sha256()
    paths = [ROOT / f for f in FILES] + [p for d in FOLDERS for p in (ROOT / d).rglob("*") if p.is_file() and p.name[0] != "."]
    for path in sorted(paths, key=lambda p: p.relative_to(ROOT).as_posix()):
        digest.update(path.relative_to(ROOT).as_posix().encode() + b"\0" + path.read_bytes().replace(b"\r\n", b"\n") + b"\0")
    return digest.hexdigest()


if __name__ == "__main__":
    print(source_hash())
