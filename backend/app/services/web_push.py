"""
Browser notifications (RFC 8030, 8291 and 8292), for owners who use the web app.

The browser gives us an address at its own push service and two keys. The message is
encrypted for that browser, so the push service can't read it. Our signing key is derived
from JWT_SECRET_KEY: nothing to set up, and if the secret changes, each browser subscribes
again the next time the web app opens.
"""
import base64
import json
import os
import time
from functools import lru_cache
from typing import Optional
from urllib.parse import urlsplit

import http_ece
import jwt
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from app.core.config import settings

# The server posts to the address a browser hands over, so only real push services are accepted.
PUSH_HOSTS = (
    "fcm.googleapis.com",          # Chrome, Edge on Android, Samsung Internet, Opera
    "push.services.mozilla.com",   # Firefox
    "push.apple.com",              # Safari
    "notify.windows.com",          # Edge
)
# An alert older than this is no longer worth waking someone for.
TTL_SECONDS = 4 * 3600
_CURVE = ec.SECP256R1()
_CURVE_ORDER = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551


def b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def b64decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def is_push_service(endpoint: str) -> bool:
    try:
        url = urlsplit(endpoint)
        port = url.port
    except ValueError:
        return False
    host = url.hostname or ""
    return (
        url.scheme == "https"
        and port in (None, 443)
        and url.username is None
        and any(host == name or host.endswith("." + name) for name in PUSH_HOSTS)
    )


def valid_keys(p256dh: str, auth: str) -> bool:
    try:
        ec.EllipticCurvePublicKey.from_encoded_point(_CURVE, b64decode(p256dh))
        return len(b64decode(auth)) == 16
    except ValueError:
        return False


@lru_cache(maxsize=2)
def _signing_key(secret: str) -> ec.EllipticCurvePrivateKey:
    seed = HKDF(hashes.SHA256(), 48, salt=None, info=b"vizinhoalert web push signing key").derive(secret.encode())
    return ec.derive_private_key(int.from_bytes(seed, "big") % (_CURVE_ORDER - 1) + 1, _CURVE)


def _raw(key: ec.EllipticCurvePrivateKey) -> bytes:
    return key.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)


def public_key() -> str:
    """What a browser needs to subscribe."""
    return b64encode(_raw(_signing_key(settings.JWT_SECRET_KEY)))


def build_request(endpoint: str, p256dh: str, auth: str, message: dict, now: Optional[float] = None) -> tuple[bytes, dict]:
    """Body and headers of the POST that delivers one message."""
    one_time = ec.generate_private_key(_CURVE)
    body = http_ece.encrypt(
        json.dumps(message, ensure_ascii=False).encode(),
        salt=os.urandom(16), private_key=one_time, dh=b64decode(p256dh), auth_secret=b64decode(auth),
        version="aes128gcm",
    )
    url, home = urlsplit(endpoint), urlsplit(settings.QR_CODE_BASE_URL)
    token = jwt.encode(
        {
            "aud": f"{url.scheme}://{url.netloc}",
            "exp": int(now or time.time()) + 12 * 3600,
            "sub": f"{home.scheme}://{home.netloc}",
        },
        _signing_key(settings.JWT_SECRET_KEY), algorithm="ES256",
    )
    return body, {
        "Authorization": f"vapid t={token}, k={public_key()}",
        "Content-Encoding": "aes128gcm",
        "Content-Type": "application/octet-stream",
        "TTL": str(TTL_SECONDS),
        "Urgency": "high",
    }
