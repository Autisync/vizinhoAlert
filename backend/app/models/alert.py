from sqlalchemy import Column, String, DateTime, Float, ForeignKey, Enum as SQLEnum, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import timedelta
import uuid
import enum

from app.core.database import Base
from app.core.clock import utcnow


class AlertType(str, enum.Enum):
    """Predefined alert types - no free text allowed"""
    LIGHTS_ON = "lights_on"
    WINDOW_OPEN = "window_open"
    ALARM_TRIGGERED = "alarm_triggered"
    PARKING_ISSUE = "parking_issue"
    DAMAGE_SPOTTED = "damage_spotted"
    TOWING_RISK = "towing_risk"
    OBSTRUCTION = "obstruction"
    GENERAL = "general"


class AlertStatus(str, enum.Enum):
    """Alert lifecycle status"""
    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"
    EXPIRED = "expired"
    FLAGGED = "flagged"


def _enum_values(enum_cls):
    # Store the lowercase values ("lights_on") the Postgres enum was created with.
    # Without this SQLAlchemy sends the member names ("LIGHTS_ON") and Postgres
    # rejects every new alert.
    return [member.value for member in enum_cls]


# Alert expiry in days (GDPR compliance - auto-delete)
ALERT_EXPIRY_DAYS = 30


class Alert(Base):
    """
    Community alert for a vehicle.
    Predefined types only - no free text to prevent misuse.
    Auto-expires after 30 days for GDPR compliance.
    """
    __tablename__ = "alerts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Who created the alert (anonymous device) - matches Postgres "sender_device_id"
    sender_device_id = Column(UUID(as_uuid=True), ForeignKey("devices.id", ondelete="CASCADE"), nullable=False)
    
    # Which vehicle the alert is for
    vehicle_id = Column(UUID(as_uuid=True), ForeignKey("vehicles.id", ondelete="CASCADE"), nullable=False)
    
    # Alert type (predefined only) - uses existing Postgres enum "alert_type"
    alert_type = Column(
        SQLEnum(AlertType, name="alert_type", create_type=False, values_callable=_enum_values),
        nullable=False
    )
    
    # Alert status - uses existing Postgres enum "alert_status"
    status = Column(
        SQLEnum(AlertStatus, name="alert_status", create_type=False, values_callable=_enum_values),
        default=AlertStatus.ACTIVE
    )
    
    # Where the sender was, rounded to about 100 m (only if they chose to share it)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    
    # Timestamps (timezone-aware to match Postgres schema)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    expires_at = Column(
        DateTime(timezone=True), 
        default=lambda: utcnow() + timedelta(days=ALERT_EXPIRY_DAYS)
    )
    
    # Notification tracking
    notification_sent_at = Column(DateTime(timezone=True), nullable=True)
    notification_channel = Column(String(10), nullable=True)  # push / email
    notification_failed_at = Column(DateTime(timezone=True), nullable=True)
    acknowledged_at = Column(DateTime(timezone=True), nullable=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    
    # Web sender's private key for reading the owner's reply, and the last status
    # the sender was told about.
    status_key = Column(String(64), nullable=True, unique=True)
    sender_notified_status = Column(String(20), nullable=True)

    # Sent by typing a plate: the sender is never told what happened to it.
    via_plate = Column(Boolean, nullable=False, default=False)

    # Abuse tracking
    is_flagged = Column(Boolean, default=False)
    flagged_at = Column(DateTime(timezone=True), nullable=True)
    flag_reason = Column(String(50), nullable=True)
    
    # Relationships
    device = relationship("Device", back_populates="alerts", foreign_keys=[sender_device_id])
    vehicle = relationship("Vehicle", back_populates="alerts")
    
    @property
    def is_expired(self) -> bool:
        return utcnow() > self.expires_at
    
    @property
    def delivery(self) -> str:
        """
        "emailed": no push could be sent, so the owner was emailed.
        "sent": the push service accepted the message for the owner's phone.
        "failed": nothing could be sent (notifications off, app removed, service error).
        "pending": not known yet.
        """
        if self.notification_sent_at is not None:
            return "emailed" if self.notification_channel == "email" else "sent"
        return "failed" if self.notification_failed_at is not None else "pending"

    def __repr__(self):
        return f"<Alert {self.alert_type.value} for vehicle {str(self.vehicle_id)[:8]}...>"
