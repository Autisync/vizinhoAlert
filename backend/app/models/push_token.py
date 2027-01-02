from sqlalchemy import Column, String, DateTime, ForeignKey, Boolean, Integer, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base
from app.core.clock import utcnow


class PushToken(Base):
    """
    Push notification token storage.
    Tokens are device-specific, not user-specific.
    """
    __tablename__ = "push_tokens"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    device_id = Column(UUID(as_uuid=True), ForeignKey("devices.id", ondelete="CASCADE"), nullable=False)
    
    # Expo push token, or the address of a browser subscription
    token = Column(Text, unique=True, nullable=False)
    platform = Column(String(20), nullable=False)  # ios, android, web
    # Browser subscriptions only: the keys messages are encrypted with
    p256dh = Column(String(100), nullable=True)
    auth = Column(String(40), nullable=True)
    
    # Status
    is_active = Column(Boolean, default=True)
    last_success_at = Column(DateTime(timezone=True), nullable=True)
    failure_count = Column(Integer, default=0)
    
    # Timestamps (timezone-aware to match Postgres schema)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    
    # Relationships
    device = relationship("Device", back_populates="push_tokens")
    
    def __repr__(self):
        return f"<PushToken {self.platform} for device {str(self.device_id)[:8]}...>"
