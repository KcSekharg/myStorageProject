from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    Agent,
    AgentStatus,
    AssignmentStatus,
    ChunkAssignment,
    Heartbeat,
    ObjectChunk,
    RebuildTask,
    RebuildTaskStatus,
    SecurityIncident,
    StorageChallenge,
    StorageObject,
    UsageRecord,
)


def leadership_metrics(db: Session) -> dict:
    since_hour = datetime.utcnow() - timedelta(hours=1)
    since_day = datetime.utcnow() - timedelta(days=7)

    heartbeats_hour = db.scalar(
        select(func.count()).select_from(Heartbeat).where(Heartbeat.recorded_at >= since_hour)
    )
    qualified_agents = db.scalar(
        select(func.count()).select_from(Agent).where(Agent.qualified_at.is_not(None))
    )
    active_agents = db.scalar(
        select(func.count()).select_from(Agent).where(Agent.status == AgentStatus.active)
    )

    allocated_gb = db.scalar(select(func.coalesce(func.sum(Agent.allocated_gb), 0.0))) or 0.0
    utilized_bytes = db.scalar(
        select(func.coalesce(func.sum(ObjectChunk.size_bytes), 0))
        .join(ChunkAssignment, ChunkAssignment.chunk_id == ObjectChunk.id)
        .where(ChunkAssignment.status == AssignmentStatus.active)
    )
    utilized_gb = (utilized_bytes or 0) / (1024**3)
    fill_rate = (utilized_gb / allocated_gb) if allocated_gb > 0 else 0.0

    proofs_total = db.scalar(
        select(func.count()).select_from(StorageChallenge).where(StorageChallenge.answered_at.is_not(None))
    )
    proofs_ok = db.scalar(
        select(func.count())
        .select_from(StorageChallenge)
        .where(StorageChallenge.success.is_(True))
    )
    proof_pass_rate = (proofs_ok or 0) / max(proofs_total or 1, 1)

    rebuild_pending = db.scalar(
        select(func.count())
        .select_from(RebuildTask)
        .where(RebuildTask.status == RebuildTaskStatus.pending)
    )
    oldest_pending = db.scalar(
        select(func.min(RebuildTask.created_at)).where(RebuildTask.status == RebuildTaskStatus.pending)
    )
    age_hours = 0.0
    if oldest_pending:
        age_hours = (datetime.utcnow() - oldest_pending).total_seconds() / 3600

    logical_bytes = db.scalar(select(func.coalesce(func.sum(StorageObject.size_bytes), 0))) or 0

    retained = db.scalar(
        select(func.count())
        .select_from(Agent)
        .where(Agent.first_seen_at <= since_day, Agent.last_heartbeat_at >= since_day)
    )

    incidents_7d = db.scalar(
        select(func.count())
        .select_from(SecurityIncident)
        .where(SecurityIncident.created_at >= since_day)
    )

    return {
        "supply": {
            "active_agents": active_agents,
            "qualified_agents": qualified_agents,
            "allocated_gb": round(allocated_gb, 2),
            "utilized_gb": round(utilized_gb, 2),
            "fill_rate": round(fill_rate, 4),
            "proof_pass_rate": round(proof_pass_rate, 4),
            "hosts_retained_7d": retained,
        },
        "demand": {
            "logical_gb": round(logical_bytes / (1024**3), 4),
        },
        "platform": {
            "heartbeats_last_hour": heartbeats_hour,
            "rebuild_queue_depth": rebuild_pending,
            "rebuild_oldest_hours": round(age_hours, 2),
            "security_incidents_7d": incidents_7d,
        },
        "trust": {
            "security_incidents_7d": incidents_7d,
        },
    }


def rebuild_median_completion_hours(db: Session, sample_limit: int = 200) -> float:
    tasks = db.scalars(
        select(RebuildTask)
        .where(
            RebuildTask.status == RebuildTaskStatus.completed,
            RebuildTask.completed_at.is_not(None),
        )
        .order_by(RebuildTask.completed_at.desc())
        .limit(sample_limit)
    ).all()
    if not tasks:
        return 0.0
    durations = [(t.completed_at - t.created_at).total_seconds() / 3600 for t in tasks if t.completed_at]
    if not durations:
        return 0.0
    durations.sort()
    mid = len(durations) // 2
    if len(durations) % 2:
        return round(durations[mid], 2)
    return round((durations[mid - 1] + durations[mid]) / 2, 2)


def unit_economics(db: Session) -> dict:
    since_month = datetime.utcnow() - timedelta(days=30)
    relay_bytes = db.scalar(
        select(func.coalesce(func.sum(UsageRecord.relay_bytes), 0)).where(UsageRecord.recorded_at >= since_month)
    )
    egress_bytes = db.scalar(
        select(func.coalesce(func.sum(UsageRecord.egress_bytes), 0)).where(UsageRecord.recorded_at >= since_month)
    )
    lm = leadership_metrics(db)
    allocated = lm["supply"]["allocated_gb"]
    utilized = lm["supply"]["utilized_gb"]
    half_life_proxy = 0.0
    if lm["supply"]["hosts_retained_7d"] and lm["supply"]["qualified_agents"]:
        half_life_proxy = round(
            7 * (1 - lm["supply"]["hosts_retained_7d"] / max(lm["supply"]["qualified_agents"], 1)),
            2,
        )
    from app.config import settings

    relay_gb = (relay_bytes or 0) / (1024**3)
    relay_cost_usd = relay_gb * settings.relay_egress_price_per_gb_usd
    return {
        "fill_rate": lm["supply"]["fill_rate"],
        "allocated_gb": allocated,
        "utilized_gb": utilized,
        "host_churn_proxy_days": half_life_proxy,
        "egress_gb_month": round((egress_bytes or 0) / (1024**3), 4),
        "relay_gb_month": round(relay_gb, 4),
        "relay_cost_usd_month": round(relay_cost_usd, 2),
        "rebuild_median_hours": rebuild_median_completion_hours(db),
        "rebuild_queue_depth": lm["platform"]["rebuild_queue_depth"],
    }