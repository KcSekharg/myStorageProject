from datetime import datetime, timedelta

from sqlalchemy import delete

from app.config import settings
from app.database import SessionLocal
from app.models import Heartbeat


def prune_old_heartbeats() -> int:
    """Drop heartbeat rows older than retention window to keep DB lean."""
    cutoff = datetime.utcnow() - timedelta(days=settings.heartbeat_retention_days)
    with SessionLocal() as db:
        result = db.execute(delete(Heartbeat).where(Heartbeat.recorded_at < cutoff))
        db.commit()
        return result.rowcount or 0