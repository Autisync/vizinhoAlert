"""Which vehicles a phone may see: the ones it owns and the ones shared with it."""
import uuid

from sqlalchemy import or_, select

from app.models.vehicle import Vehicle
from app.models.vehicle_member import VehicleMember


def can_access(device_id: uuid.UUID):
    """SQL condition on Vehicle."""
    shared = select(VehicleMember.vehicle_id).where(VehicleMember.device_id == device_id)
    return or_(Vehicle.device_id == device_id, Vehicle.id.in_(shared))
