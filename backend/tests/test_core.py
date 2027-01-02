from types import SimpleNamespace

import pytest
from starlette.datastructures import Headers

from app.core import rate_limiter
from app.core.config import DEFAULT_JWT_SECRET, Settings
from app.core.security import create_access_token, generate_code, hash_code


def make_request(peer: str, headers: dict | None = None):
    return SimpleNamespace(client=SimpleNamespace(host=peer), headers=Headers(headers or {}))


def test_proxy_headers_ignored_from_the_internet():
    req = make_request("203.0.113.9", {"CF-Connecting-IP": "1.2.3.4", "X-Forwarded-For": "5.6.7.8"})
    assert rate_limiter.get_client_ip(req) == "203.0.113.9"


def test_proxy_headers_trusted_from_local_tunnel():
    assert rate_limiter.get_client_ip(make_request("127.0.0.1", {"CF-Connecting-IP": "1.2.3.4"})) == "1.2.3.4"
    req = make_request("172.18.0.1", {"X-Forwarded-For": "9.9.9.9, 10.0.0.5"})
    assert rate_limiter.get_client_ip(req) == "9.9.9.9"


def test_cloudflare_header_cannot_be_faked_through_an_open_reverse_proxy():
    def ip(**headers):
        return rate_limiter.get_client_ip(make_request("172.18.0.2", {k.replace("_", "-"): v for k, v in headers.items()}))
    assert ip(X_Forwarded_For="203.0.113.9", CF_Connecting_IP="1.2.3.4") == "203.0.113.9"           # not Cloudflare
    assert ip(X_Forwarded_For="6.6.6.6, 203.0.113.9") == "203.0.113.9"                               # first hop is made up
    assert ip(X_Forwarded_For="104.16.0.7", CF_Connecting_IP="1.2.3.4") == "1.2.3.4"                 # through Cloudflare
    assert ip(X_Forwarded_For="172.18.0.5", CF_Connecting_IP="1.2.3.4") == "1.2.3.4"                 # through the tunnel


def test_ipv6_neighbours_share_a_limit():
    a, b = (rate_limiter.get_rate_limit_key(make_request(h, {})) for h in ("2001:db8::1", "2001:db8::ffff:2"))
    assert a == b != rate_limiter.get_rate_limit_key(make_request("2001:db8:0:1::1", {}))


def test_production_refuses_example_jwt_secret():
    with pytest.raises(RuntimeError):
        Settings(APP_ENV="production", JWT_SECRET_KEY=DEFAULT_JWT_SECRET).check_production_safety()
    with pytest.raises(RuntimeError):
        Settings(APP_ENV="production", JWT_SECRET_KEY="").check_production_safety()
    Settings(APP_ENV="production", JWT_SECRET_KEY="x" * 48).check_production_safety()
    Settings(APP_ENV="development").check_production_safety()


def test_code_hash_ignores_formatting():
    code = generate_code()
    assert hash_code(code.lower().replace("-", " ")) == hash_code(code)
    assert hash_code(code) != hash_code(generate_code())


def test_token_round_trip():
    import uuid

    import jwt

    from app.core.config import settings

    device = uuid.uuid4()
    token = create_access_token(device)
    payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    assert payload["sub"] == str(device) and payload["type"] == "device"


def test_sticker_png():
    import base64

    from PIL import Image
    import io

    from app.services.qr_service import generate_qr_code

    url, data = generate_qr_code("x" * 43, "K7M4QX")
    assert url.endswith("/vehicle/" + "x" * 43)
    png = Image.open(io.BytesIO(base64.b64decode(data.split(",", 1)[1])))
    assert png.size == (800, 1060)


def test_locale_helpers():
    from app.core.i18n import alert_message, locale_from_accept_language, normalize_locale

    assert normalize_locale("pt-BR") == "pt" and normalize_locale("en_GB") == "en"
    assert normalize_locale("fr") == "pt"
    assert locale_from_accept_language("en-GB,en;q=0.9,pt;q=0.8") == "en"
    assert locale_from_accept_language("de-DE,de;q=0.9") == "en"
    assert alert_message("pt", "lights_on").startswith("As luzes")
