from sqlalchemy import Column, String, DateTime, Float, Boolean, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base
from app.core.clock import utcnow


class Device(Base):
    """
    Anonymous device registration.
    No name or phone number. The owner may add an email as a backup for push.
    """
    __tablename__ = "devices"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    device_id_hash = Column(String(64), unique=True, nullable=False, index=True)
    anonymous_token = Column(String(64), unique=True, nullable=False)
    
    # Optional verified email, used only when no push can be sent.
    email = Column(String(254), nullable=True)
    email_pending = Column(String(254), nullable=True)
    email_code_hash = Column(String(64), nullable=True)
    email_code_sent_at = Column(DateTime(timezone=True), nullable=True)
    email_code_attempts = Column(Integer, nullable=False, default=0)
    
    # Settings
    alert_radius_km = Column(Float, default=2.0)
    is_active = Column(Boolean, default=True)
    
    # Ban/trust fields (matching Postgres schema)
    is_banned = Column(Boolean, default=False)
    ban_reason = Column(String(50), nullable=True)
    ban_expires_at = Column(DateTime(timezone=True), nullable=True)
    trust_score = Column(Integer, default=100)

    # Language for push messages ("pt" / "en"); web senders are flagged so they
    # can be treated with tighter limits.
    locale = Column(String(8), nullable=True)
    is_web = Column(Boolean, default=False)
    
    # Timestamps (timezone-aware to match Postgres schema)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    last_seen_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    
    # GDPR retention marker
    delete_after = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    vehicles = relationship("Vehicle", back_populates="device", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="device", cascade="all, delete-orphan", foreign_keys="Alert.sender_device_id")
    push_tokens = relationship("PushToken", back_populates="device", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Device {str(self.id)[:8]}...>"
