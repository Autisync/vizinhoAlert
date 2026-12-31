from datetime import datetime, timezone


def utcnow() -> datetime:
    """Timezone-aware current time; every timestamp column is TIMESTAMP WITH TIME ZONE."""
    return datetime.now(timezone.utc)
