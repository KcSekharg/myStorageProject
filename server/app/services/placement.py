"""Replica placement across qualified agents (distinct region heuristic)."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models import Agent, AgentStatus, AssignmentStatus, ChunkAssignment, ObjectChunk, StorageObject


def tier_replica_plan(tier: str) -> dict:
    if tier == "edge_archive":
        return {"encoding": "erasure_sharded", "shard_count": 3, "replica_count": 5}
    if tier == "edge_infrequent":
        return {"encoding": "full_replica", "shard_count": 1, "replica_count": 3}
    return {"encoding": "full_replica", "shard_count": 1, "replica_count": 3}


def _agents_used_bytes_map(db: Session, agent_ids: list[str]) -> dict[str, int]:
    if not agent_ids:
        return {}
    rows = db.execute(
        select(ChunkAssignment.agent_id, func.coalesce(func.sum(ObjectChunk.size_bytes), 0))
        .join(ObjectChunk, ObjectChunk.id == ChunkAssignment.chunk_id)
        .where(
            ChunkAssignment.agent_id.in_(agent_ids),
            ChunkAssignment.status.in_([AssignmentStatus.pending, AssignmentStatus.active]),
        )
        .group_by(ChunkAssignment.agent_id)
    ).all()
    return {agent_id: int(total) for agent_id, total in rows}


def select_agents_for_replicas(db: Session, *, replica_count: int, exclude_ids: set[str] | None = None) -> list[Agent]:
    exclude_ids = exclude_ids or set()
    candidates = list(
        db.scalars(
            select(Agent).where(
                Agent.status == AgentStatus.active,
                Agent.allocated_gb > 0,
                Agent.qualified_at.is_not(None),
            )
        ).all()
    )

    usage = _agents_used_bytes_map(db, [a.id for a in candidates])

    def has_capacity(agent: Agent) -> bool:
        used_gb = usage.get(agent.id, 0) / (1024**3)
        return used_gb < agent.allocated_gb

    picked: list[Agent] = []
    regions_seen: set[str] = set()
    fingerprints_seen: set[str] = set()

    for agent in sorted(candidates, key=lambda a: (-a.allocated_gb, a.id)):
        if agent.id in exclude_ids or not has_capacity(agent):
            continue
        if agent.device_fingerprint and agent.device_fingerprint in fingerprints_seen:
            continue
        region_key = (agent.region or "unknown").lower()
        if region_key in regions_seen and len(picked) < replica_count:
            continue
        picked.append(agent)
        regions_seen.add(region_key)
        if agent.device_fingerprint:
            fingerprints_seen.add(agent.device_fingerprint)
        if len(picked) >= replica_count:
            return picked

    fallback = list(
        db.scalars(
            select(Agent).where(
                Agent.status == AgentStatus.active,
                Agent.allocated_gb > 0,
            )
        ).all()
    )
    usage.update(_agents_used_bytes_map(db, [a.id for a in fallback if a.id not in usage]))

    for agent in fallback:
        if len(picked) >= replica_count:
            break
        if agent.id in exclude_ids or agent in picked:
            continue
        used_gb = usage.get(agent.id, 0) / (1024**3)
        if used_gb >= agent.allocated_gb:
            continue
        picked.append(agent)
    return picked


def assign_replicas_for_chunk(db: Session, chunk: ObjectChunk, replica_count: int) -> list[ChunkAssignment]:
    agents = select_agents_for_replicas(db, replica_count=replica_count)
    rows: list[ChunkAssignment] = []
    for agent in agents:
        row = ChunkAssignment(chunk_id=chunk.id, agent_id=agent.id, status=AssignmentStatus.pending)
        db.add(row)
        rows.append(row)
    return rows


def assignments_for_agent(db: Session, agent: Agent) -> list[dict]:
    if agent.status not in (AgentStatus.active, AgentStatus.pending) or agent.allocated_gb <= 0:
        return []

    rows = db.scalars(
        select(ChunkAssignment)
        .where(
            ChunkAssignment.agent_id == agent.id,
            ChunkAssignment.status.in_([AssignmentStatus.pending, AssignmentStatus.active]),
        )
        .options(joinedload(ChunkAssignment.chunk).joinedload(ObjectChunk.object))
        .limit(20)
    ).all()

    return [
        {
            "assignment_id": row.id,
            "chunk_id": row.chunk.id,
            "object_id": row.chunk.object.id,
            "object_key": row.chunk.object.object_key,
            "chunk_index": row.chunk.chunk_index,
            "size_bytes": row.chunk.size_bytes,
            "checksum_sha256": row.chunk.checksum_sha256,
            "action": "download_and_store",
            "download_url": f"/api/v1/agents/me/assignments/{row.id}/blob",
        }
        for row in rows
    ]


def placement_note_for_object(replica_count: int, encoding: str) -> str:
    return f"{encoding}: {replica_count} edge placements across distinct regions"


def wipe_agent_assignments(db: Session, agent_id: str) -> tuple[int, set[str]]:
    rows = db.scalars(
        select(ChunkAssignment).where(
            ChunkAssignment.agent_id == agent_id,
            ChunkAssignment.status != AssignmentStatus.wiped,
        )
    ).all()
    chunk_ids: set[str] = set()
    for row in rows:
        row.status = AssignmentStatus.wiped
        chunk_ids.add(row.chunk_id)
    return len(rows), chunk_ids


def count_active_replicas(db: Session, obj: StorageObject) -> int:
    return (
        db.scalar(
            select(func.count())
            .select_from(ChunkAssignment)
            .join(ObjectChunk, ObjectChunk.id == ChunkAssignment.chunk_id)
            .where(
                ObjectChunk.object_id == obj.id,
                ChunkAssignment.status == AssignmentStatus.active,
            )
        )
        or 0
    )