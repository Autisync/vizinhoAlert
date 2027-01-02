import uuid

from sqlalchemy import Column, DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID

from app.core.clock import utcnow
from app.core.database import Base


class Sticker(Base):
    """A pre-printed sticker. Only whoever holds its slip (the activation code) can claim it."""
    __tablename__ = "stickers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    qr_code_token = Column(String(64), unique=True, nullable=False)
    activation_code_hash = Column(String(64), unique=True, nullable=False)
    # Printed in large letters under the QR, for people who can't scan it.
    short_code = Column(String(6), unique=True, nullable=True)
    batch = Column(String(50), nullable=False)
    # NULL again when the vehicle is deleted, so the sticker can be reused with its code.
    vehicle_id = Column(UUID(as_uuid=True), ForeignKey("vehicles.id", ondelete="SET NULL"), nullable=True)
    activated_at = Column(DateTime(timezone=True), nullable=True)
    cancelled_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
