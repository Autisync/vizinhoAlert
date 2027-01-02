import enum
from datetime import datetime
from typing import List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator

from app.models.alert import AlertStatus, AlertType

# Did the owner's phone get a push? See Alert.delivery.
AlertDelivery = Literal["pending", "sent", "emailed", "failed"]


def round_position(value: Optional[float]) -> Optional[float]:
    """Three decimals, about 100 m: enough to recognise the street, not the exact spot."""
    return None if value is None else round(value, 3)


class FindCodeRequest(BaseModel):
    code: str = Field(..., max_length=20)


class FindCodeResponse(BaseModel):
    qr_code_token: str


class AlertCreateRequest(BaseModel):
    """Request to create an alert for a vehicle"""
    vehicle_qr_token: str = Field(..., min_length=16, max_length=64, description="QR code token from scanned vehicle")
    alert_type: AlertType
    # Optional: a sender who refuses location can still alert.
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)

    _round = field_validator("latitude", "longitude")(round_position)

    @field_validator("alert_type", mode="before")
    @classmethod
    def normalize_alert_type(cls, v):
        """'LIGHTS_ON' and 'lights_on' are both accepted."""
        if isinstance(v, str):
            return v.strip().lower()
        return v


class AlertReportReason(str, enum.Enum):
    FALSE_ALERT = "false_alert"
    HARASSMENT = "harassment"
    SPAM = "spam"


class AlertReportRequest(BaseModel):
    reason: AlertReportReason = AlertReportReason.FALSE_ALERT


class AlertResponse(BaseModel):
    """Alert information response"""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    alert_type: AlertType
    status: AlertStatus = AlertStatus.ACTIVE
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    created_at: datetime
    expires_at: datetime
    notification_sent_at: Optional[datetime] = None
    # Reported by plate: the sender won't see the owner's answer.
    via_plate: bool = False
    delivery: AlertDelivery = "pending"
    acknowledged_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    is_flagged: bool = False

    @field_serializer("id")
    def serialize_id(self, id: UUID) -> str:
        return str(id)


class AlertListResponse(BaseModel):
    """List of alerts response"""
    alerts: List[AlertResponse]
    total: int
    has_more: bool


class SentAlert(BaseModel):
    """An alert this device sent: what it was and how the owner answered."""
    id: UUID
    alert_type: AlertType
    status: AlertStatus
    created_at: datetime
    acknowledged_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    vehicle_nickname: Optional[str] = None
    delivery: AlertDelivery = "pending"

    @field_serializer("id")
    def serialize_id(self, id: UUID) -> str:
        return str(id)


class SentAlertListResponse(BaseModel):
    alerts: List[SentAlert]
