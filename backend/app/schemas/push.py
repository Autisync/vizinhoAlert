from pydantic import BaseModel, ConfigDict, Field, field_serializer
from datetime import datetime
from uuid import UUID


class PushTokenRegisterRequest(BaseModel):
    """Request to register push notification token"""
    token: str = Field(..., min_length=10, max_length=255, pattern=r"^(ExponentPushToken|ExpoPushToken)\[.+\]$")
    platform: str = Field(..., pattern="^(ios|android)$")


class PushTokenDeleteRequest(BaseModel):
    """Token goes in the body, not the URL, so it never lands in proxy logs."""
    token: str = Field(..., min_length=10, max_length=255)


class PushTokenResponse(BaseModel):
    """Push token registration response"""
    id: UUID
    platform: str
    is_active: bool
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)
    
    @field_serializer('id')
    def serialize_id(self, id: UUID) -> str:
        return str(id)
