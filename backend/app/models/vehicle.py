from sqlalchemy import Column, String, DateTime, ForeignKey, Boolean, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base
from app.core.clock import utcnow


class Vehicle(Base):
    """
    Vehicle registration with hashed identifier.
    No license plate stored - only one-way hash.
    GDPR Compliant: No PII, hash cannot be reversed.
    """
    __tablename__ = "vehicles"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    device_id = Column(UUID(as_uuid=True), ForeignKey("devices.id", ondelete="CASCADE"), nullable=False)
    
    # Hashed vehicle identifier (one-way hash of license plate or VIN)
    vehicle_id_hash = Column(String(64), unique=True, nullable=False, index=True)
    
    # QR code unique identifier (for generating QR)
    qr_code_token = Column(String(64), unique=True, nullable=False)
    
    # Optional nickname (user-defined, stored locally preferred)
    nickname = Column(String(50), nullable=True)
    # Shown to anyone who scans the sticker, e.g. "Back in 10 min".
    driver_note = Column(String(80), nullable=True)
    
    # Lets the owner move the vehicle to a new phone. NULL until they ask for a code.
    recovery_code_hash = Column(String(64), nullable=True)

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

    def __repr__(self):
        return f"<Vehicle {str(self.id)[:8]}...>"
