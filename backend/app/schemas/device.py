from pydantic import BaseModel, ConfigDict, Field, field_serializer
from typing import Optional
from datetime import datetime
from uuid import UUID


class DeviceRegisterRequest(BaseModel):
    """Request to register a new anonymous device"""
    device_id: str = Field(..., min_length=16, max_length=64, description="Unique device identifier")
    # Phone language, e.g. "pt-PT"; push messages are sent in it.
    locale: Optional[str] = Field(None, max_length=16)


class DeviceRegisterResponse(BaseModel):
    """Response after device registration"""
    access_token: str
    token_type: str = "bearer"
    device_uuid: str
    
    model_config = ConfigDict(from_attributes=True)


class DeviceUpdateRequest(BaseModel):
    """Update this phone's settings (all fields optional)"""
    locale: Optional[str] = Field(None, max_length=16)
    alert_radius_km: Optional[float] = Field(None, ge=0.5, le=5.0)


class DeviceResponse(BaseModel):
    """Device information response"""
    id: UUID
    alert_radius_km: float
    locale: Optional[str] = None
    is_active: bool
    created_at: datetime
    last_seen_at: datetime
    # Verified backup address, one still waiting for its code, and whether email works here.
    email: Optional[str] = None
    email_pending: Optional[str] = None
    email_available: bool = False
    
    model_config = ConfigDict(from_attributes=True)
    
    @field_serializer('id')
    def serialize_id(self, id: UUID) -> str:
        return str(id)


class EmailRequest(BaseModel):
    email: str = Field(..., max_length=254, pattern=r"^[^@\s,;<>\"]+@[^@\s,;<>\"]+\.[^@\s,;<>\".]+$")


class EmailVerifyRequest(BaseModel):
    code: str = Field(..., pattern=r"^[0-9]{6}$")
