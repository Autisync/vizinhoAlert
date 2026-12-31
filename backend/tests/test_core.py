from types import SimpleNamespace

import pytest

from app.core import rate_limiter
from app.core.config import DEFAULT_JWT_SECRET, Settings
from app.core.security import create_access_token, hash_vehicle_id


def make_request(peer: str, headers: dict | None = None):
    return SimpleNamespace(client=SimpleNamespace(host=peer), headers=headers or {})


def test_proxy_headers_ignored_from_the_internet():
    req = make_request("203.0.113.9", {"CF-Connecting-IP": "1.2.3.4", "X-Forwarded-For": "5.6.7.8"})
    assert rate_limiter.get_client_ip(req) == "203.0.113.9"


def test_proxy_headers_trusted_from_local_tunnel():
    assert rate_limiter.get_client_ip(make_request("127.0.0.1", {"CF-Connecting-IP": "1.2.3.4"})) == "1.2.3.4"
    req = make_request("172.18.0.1", {"X-Forwarded-For": "9.9.9.9, 10.0.0.5"})
    assert rate_limiter.get_client_ip(req) == "9.9.9.9"


def test_production_refuses_example_jwt_secret():
    with pytest.raises(RuntimeError):
        Settings(APP_ENV="production", JWT_SECRET_KEY=DEFAULT_JWT_SECRET).check_production_safety()
    with pytest.raises(RuntimeError):
        Settings(APP_ENV="production", JWT_SECRET_KEY="").check_production_safety()
    Settings(APP_ENV="production", JWT_SECRET_KEY="x" * 48).check_production_safety()
    Settings(APP_ENV="development").check_production_safety()


def test_vehicle_hash_ignores_formatting():
    assert hash_vehicle_id("ab-12 cde") == hash_vehicle_id("AB12CDE")


def test_token_round_trip():
    import uuid

    import jwt

    from app.core.config import settings

    device = uuid.uuid4()
    token = create_access_token(device)
    payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    assert payload["sub"] == str(device) and payload["type"] == "device"
