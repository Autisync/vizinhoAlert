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


# https://www.cloudflare.com/ips/
CLOUDFLARE = [ipaddress.ip_network(net) for net in (
    "103.21.244.0/22", "103.22.200.0/22", "103.31.4.0/22", "104.16.0.0/13", "104.24.0.0/14",
    "108.162.192.0/18", "131.0.72.0/22", "141.101.64.0/18", "162.158.0.0/15", "172.64.0.0/13",
    "173.245.48.0/20", "188.114.96.0/20", "190.93.240.0/20", "197.234.240.0/22", "198.41.128.0/17",
    "2400:cb00::/32", "2606:4700::/32", "2803:f800::/32", "2405:b500::/32", "2405:8100::/32",
    "2a06:98c0::/29", "2c0f:f248::/32",
)]


def _address(text: str):
    try:
        return ipaddress.ip_address(text.strip())
    except ValueError:
        return None


def get_client_ip(request: Request) -> str:
    """
    The caller's IP. Proxy headers count only when the request reached us through
    a trusted proxy (Cloudflare tunnel / reverse proxy on the same host or network).
    Anyone can send CF-Connecting-IP to a reverse proxy that is open to the internet, so
    it only counts if that proxy was called by Cloudflare or from our own network.
    """
    peer = request.client.host if request.client else "unknown"
    if not _is_trusted_proxy(peer):
        return peer

    # The right-most address not belonging to our own proxies is whoever called them.
    hops = [h.strip() for h in ",".join(request.headers.getlist("X-Forwarded-For")).split(",") if h.strip()]
    caller = next((h for h in reversed(hops) if not _is_trusted_proxy(h)), None)
    address = _address(caller) if caller else None
    if caller is None or (address and any(address in net for net in CLOUDFLARE)):
        visitor = _address(request.headers.get("CF-Connecting-IP", ""))
        if visitor:
            return str(visitor)
    return caller or peer


def get_rate_limit_key(request: Request) -> str:
    ip = get_client_ip(request)
    address = _address(ip)
    if address and address.version == 6:  # one connection usually owns a whole /64
        ip = str(ipaddress.ip_network((address, 64), strict=False))
    return f"ip:{ip}"


# In-memory limits: fine for the single API container. With several replicas,
# point slowapi at Redis (storage_uri) so they share counters.
limiter = Limiter(key_func=get_rate_limit_key)
