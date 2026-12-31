import ipaddress
from functools import lru_cache
from typing import List

from fastapi import Request
from slowapi import Limiter

from app.core.config import settings


@lru_cache()
def _trusted_networks() -> List[ipaddress._BaseNetwork]:
    nets = []
    for part in settings.TRUSTED_PROXIES.split(","):
        part = part.strip()
        if part:
            nets.append(ipaddress.ip_network(part, strict=False))
    return nets


def _is_trusted_proxy(host: str) -> bool:
    try:
        addr = ipaddress.ip_address(host)
    except ValueError:
        return False
    return any(addr in net for net in _trusted_networks())


def get_client_ip(request: Request) -> str:
    """
    The caller's IP. Proxy headers count only when the request reached us through
    a trusted proxy (Cloudflare tunnel / reverse proxy on the same host or network).
    """
    peer = request.client.host if request.client else "unknown"
    if not _is_trusted_proxy(peer):
        return peer

    cf_ip = request.headers.get("CF-Connecting-IP")
    if cf_ip:
        return cf_ip.strip()

    xff = request.headers.get("X-Forwarded-For")
    if xff:
        # The right-most address not belonging to our own proxies is the real client.
        for hop in reversed([h.strip() for h in xff.split(",") if h.strip()]):
            if not _is_trusted_proxy(hop):
                return hop

    return peer


def get_rate_limit_key(request: Request) -> str:
    return f"ip:{get_client_ip(request)}"


# In-memory limits: fine for the single API container. With several replicas,
# point slowapi at Redis (storage_uri) so they share counters.
limiter = Limiter(key_func=get_rate_limit_key)
