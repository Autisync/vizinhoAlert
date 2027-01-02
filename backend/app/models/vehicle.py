from sqlalchemy import Column, String, DateTime, ForeignKey, Boolean, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base
from app.core.clock import utcnow


class Vehicle(Base):
    """
    A vehicle is its sticker. The plate is optional and only kept scrambled.
    """
    __tablename__ = "vehicles"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    device_id = Column(UUID(as_uuid=True), ForeignKey("devices.id", ondelete="CASCADE"), nullable=False)
    
    # QR code unique identifier (for generating QR)
    qr_code_token = Column(String(64), unique=True, nullable=False)
    
    # The short code printed on the sticker. NULL until the sticker is first shown.
    short_code = Column(String(6), unique=True, nullable=True)
    # Only if the owner added it (verified stickers only). Several vehicles may share one.
    plate_hash = Column(String(64), nullable=True)

    # Optional nickname (user-defined, stored locally preferred)
    nickname = Column(String(50), nullable=True)
    # Shown to anyone who scans the sticker, e.g. "Back in 10 min".
    driver_note = Column(String(80), nullable=True)
    
    # Lets the owner move the vehicle to a new phone. NULL until they ask for a code.
    recovery_code_hash = Column(String(64), nullable=True)
    # One-time code that lets another driver's phone in.
    share_code_hash = Column(String(64), nullable=True)
    share_code_expires_at = Column(DateTime(timezone=True), nullable=True)
    # Claimed with the activation code that came with a pre-printed sticker.
    is_verified = Column(Boolean, nullable=False, default=False)

    # Status
    is_active = Column(Boolean, default=True)
    
    # Abuse tracking (matching Postgres schema)
    alert_count_received = Column(Integer, default=0)
    false_alert_count = Column(Integer, default=0)
    
    # Timestamps (timezone-aware to match Postgres schema)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    
    # Relationships
    device = relationship("Device", back_populates="vehicles")
    alerts = relationship("Alert", back_populates="vehicle", cascade="all, delete-orphan")
    
    @property
    def has_recovery_code(self) -> bool:
        return self.recovery_code_hash is not None

    @property
    def has_plate(self) -> bool:
        return self.plate_hash is not None

    def __repr__(self):
        return f"<Vehicle {str(self.id)[:8]}...>"
