from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator, model_validator
from datetime import datetime
from uuid import UUID

from app.services import web_push


class PushTokenRegisterRequest(BaseModel):
    """Request to register push notification token"""
    token: str = Field(..., min_length=10, max_length=255, pattern=r"^(ExponentPushToken|ExpoPushToken)\[.+\]$")
    platform: str = Field(..., pattern="^(ios|android)$")


class WebPushKeys(BaseModel):
    p256dh: str = Field(..., max_length=100)
    auth: str = Field(..., max_length=40)

    @model_validator(mode="after")
    def _check(self):
        if not web_push.valid_keys(self.p256dh, self.auth):
            raise ValueError("These aren't a browser's push keys")
        return self


class WebPushRegisterRequest(BaseModel):
    """A browser's PushSubscription, as its toJSON() gives it."""
    endpoint: str = Field(..., max_length=1000)
    keys: WebPushKeys

    @field_validator("endpoint")
    @classmethod
    def _known_service(cls, v: str) -> str:
        if not web_push.is_push_service(v):
            raise ValueError("This browser's push service isn't supported")
        return v


class WebPushKeyResponse(BaseModel):
    public_key: str


class PushTokenDeleteRequest(BaseModel):
    """Token goes in the body, not the URL, so it never lands in proxy logs."""
    token: str = Field(..., min_length=10, max_length=1000)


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
