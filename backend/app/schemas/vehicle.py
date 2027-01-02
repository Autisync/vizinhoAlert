from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator

from app.core.security import normalize_code


def _strip(v: Optional[str]) -> Optional[str]:
    return v.strip() if isinstance(v, str) else v


class VehicleRegisterRequest(BaseModel):
    """
    Register a vehicle with a sticker the owner prints at home. App versions up to 1.2.0
    also send the plate as `vehicle_id`; it is ignored and never stored.
    """
    nickname: Optional[str] = Field(None, max_length=50)
    driver_note: Optional[str] = Field(None, max_length=80)

    _strip = field_validator("nickname", "driver_note")(_strip)


class VehicleResponse(BaseModel):
    """Vehicle information response"""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    qr_code_token: str
    nickname: Optional[str]
    driver_note: Optional[str] = None
    is_active: bool
    created_at: datetime
    # Claimed with the activation code of a pre-printed sticker.
    is_verified: bool = False
    has_recovery_code: bool = False
    # Owner only: people can report this car by typing its plate.
    has_plate: bool = False
    # "member": another driver shared the vehicle with this phone.
    role: Literal["owner", "member"] = "owner"
    # How many other phones get this vehicle's alerts (owners only see this).
    shared_with: int = 0

    @field_serializer("id")
    def serialize_id(self, id: UUID) -> str:
        return str(id)


class VehicleCodeResponse(BaseModel):
    """Shown once: only a hash of the code is stored."""
    code: str
    expires_at: Optional[datetime] = None


class RedeemRequest(BaseModel):
    """Any code the app or a sticker slip shows: activation, recovery or share."""
    code: str = Field(..., min_length=12, max_length=32)


class RedeemResponse(BaseModel):
    kind: Literal["activated", "recovered", "joined"]
    vehicle: VehicleResponse


class PlateRequest(BaseModel):
    """A plate as typed. No country rules: it only has to match what someone else types."""
    plate: str = Field(..., max_length=20)

    @field_validator("plate")
    @classmethod
    def _check(cls, v: str) -> str:
        plate = normalize_code(v)
        if not 4 <= len(plate) <= 11:
            raise ValueError("Enter the whole number plate")
        return plate


class VehicleUpdateRequest(BaseModel):
    """Change the nickname or the note shown to people who scan. Empty string clears it."""
    nickname: Optional[str] = Field(None, max_length=50)
    driver_note: Optional[str] = Field(None, max_length=80)

    _strip = field_validator("nickname", "driver_note")(_strip)


class VehicleQRResponse(BaseModel):
    """QR code generation response"""
    qr_code_url: str
    qr_code_data: str  # Base64 encoded PNG
    vehicle_id: str
