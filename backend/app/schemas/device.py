from pydantic import BaseModel, ConfigDict, Field, field_serializer
from typing import Optional
from datetime import datetime
from uuid import UUID


class DeviceRegisterRequest(BaseModel):
    """Request to register a new anonymous device"""
    device_id: str = Field(..., min_length=16, max_length=64, description="Unique device identifier")
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    # Phone language, e.g. "pt-PT"; push messages are sent in it.
    locale: Optional[str] = Field(None, max_length=16)


class DeviceRegisterResponse(BaseModel):
    """Response after device registration"""
    access_token: str
    token_type: str = "bearer"
    device_uuid: str
    
    model_config = ConfigDict(from_attributes=True)


class DeviceUpdateLocationRequest(BaseModel):
    """Update this phone's settings (all fields optional)"""
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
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
    
    model_config = ConfigDict(from_attributes=True)
    
    @field_serializer('id')
    def serialize_id(self, id: UUID) -> str:
        return str(id)
