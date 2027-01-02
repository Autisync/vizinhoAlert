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


security = HTTPBearer()


def hash_device_id(device_id: str) -> str:
    """Hash device ID for privacy using pepper from settings"""
    return hashlib.sha256(f"{settings.DEVICE_HASH_PEPPER}{device_id}".encode()).hexdigest()


# No 0/O, 1/I/L: codes are meant to be written down and typed back.
CODE_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"
SHORT_CODE_LENGTH = 6


def generate_code() -> str:
    """12 random characters (about 59 bits), shown as XXXX-XXXX-XXXX."""
    raw = "".join(secrets.choice(CODE_ALPHABET) for _ in range(12))
    return "-".join((raw[:4], raw[4:8], raw[8:]))


def hash_code(code: str) -> str:
    """Activation, recovery and share codes. Case, spaces and dashes don't matter."""
    return hashlib.sha256(f"{settings.VEHICLE_HASH_PEPPER}code:{normalize_code(code)}".encode()).hexdigest()


def normalize_code(text: str) -> str:
    """What someone typed, without spaces, dashes or lower case. Works for plates too."""
    return "".join(c for c in text.upper() if c.isascii() and c.isalnum())


def generate_short_code() -> str:
    """Six characters (887 million codes). It opens the same page as the QR, so it isn't secret."""
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(SHORT_CODE_LENGTH))


def hash_plate(plate: str) -> str:
    return hashlib.sha256(f"{settings.VEHICLE_HASH_PEPPER}plate:{normalize_code(plate)}".encode()).hexdigest()


def hash_email_code(device_id: uuid.UUID, code: str) -> str:
    """Tied to one phone: a six-digit code is only safe with few attempts (see auth.py)."""
    return hashlib.sha256(f"{settings.DEVICE_HASH_PEPPER}email:{device_id}:{code}".encode()).hexdigest()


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
