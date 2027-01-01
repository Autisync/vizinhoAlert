from datetime import datetime, timedelta, timezone
from typing import Optional
import hashlib
import secrets
import uuid

import jwt
from jwt import InvalidTokenError
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.config import settings
from app.core.plate_validation import normalize_plate


security = HTTPBearer()


def hash_vehicle_id(vehicle_id: str) -> str:
    """
    Hash vehicle ID for privacy - one-way hash using pepper from settings.
    IMPORTANT: vehicle_id should already be normalized (uppercase, no spaces/dashes).
    This ensures consistent hashing regardless of input format.
    """
    # Normalize before hashing to ensure consistency
    # "ab-12 cde" and "AB12CDE" will produce the same hash
    normalized = normalize_plate(vehicle_id)
    return hashlib.sha256(f"{settings.VEHICLE_HASH_PEPPER}{normalized}".encode()).hexdigest()


def hash_device_id(device_id: str) -> str:
    """Hash device ID for privacy using pepper from settings"""
    return hashlib.sha256(f"{settings.DEVICE_HASH_PEPPER}{device_id}".encode()).hexdigest()


# No 0/O, 1/I/L: the code is meant to be written down and typed back.
RECOVERY_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"


def generate_recovery_code() -> str:
    """12 random characters (about 59 bits), shown as XXXX-XXXX-XXXX."""
    raw = "".join(secrets.choice(RECOVERY_ALPHABET) for _ in range(12))
    return "-".join((raw[:4], raw[4:8], raw[8:]))


def hash_recovery_code(code: str) -> str:
    """Case, spaces and dashes don't matter when the code is typed back."""
    normalized = "".join(c for c in code.upper() if c.isalnum())
    return hashlib.sha256(f"{settings.VEHICLE_HASH_PEPPER}recovery:{normalized}".encode()).hexdigest()


def generate_anonymous_token() -> str:
    """Generate a random anonymous token for device"""
    return secrets.token_urlsafe(32)


def create_access_token(device_id: uuid.UUID, expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT access token for device. device_id must be a UUID."""
    # Store UUID as string in JWT
    to_encode = {"sub": str(device_id), "type": "device"}
    
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire, "iat": now})
    
    encoded_jwt = jwt.encode(
        to_encode, 
        settings.JWT_SECRET_KEY, 
        algorithm=settings.JWT_ALGORITHM
    )
    return encoded_jwt


def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> uuid.UUID:
    """Verify JWT token and return device_id as UUID"""
    token = credentials.credentials
    
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )
        device_id_str: str = payload.get("sub")
        
        if device_id_str is None or payload.get("type") != "device":
            raise credentials_exception
        
        # Parse and return as UUID
        return uuid.UUID(device_id_str)
        
    except (InvalidTokenError, ValueError):
        raise credentials_exception


def verify_token_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(
        HTTPBearer(auto_error=False)
    )
) -> Optional[uuid.UUID]:
    """Optionally verify JWT token, returns UUID or None"""
    if credentials is None:
        return None
    
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )
        device_id_str = payload.get("sub")
        if device_id_str is None:
            return None
        return uuid.UUID(device_id_str)
    except (InvalidTokenError, ValueError):
        return None
