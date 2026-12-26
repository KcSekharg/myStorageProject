from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    AssignmentStatus,
    ChunkAssignment,
    ObjectChunk,
    RebuildTask,
    RebuildTaskStatus,
    StorageObject,
)
from app.services.placement import assign_replicas_for_chunk, count_active_replicas


def enqueue_chunk_rebuild(db: Session, chunk_id: str, reason: str) -> RebuildTask | None:
    existing = db.scalar(
        select(RebuildTask).where(
            RebuildTask.chunk_id == chunk_id,
            RebuildTask.status == RebuildTaskStatus.pending,
        )
    )
    if existing:
        return None
    task = RebuildTask(chunk_id=chunk_id, reason=reason)
    db.add(task)
    return task


def scan_under_replicated_chunks(db: Session) -> int:
    """Enqueue rebuild when active replicas fall below object replica_count."""
    enqueued = 0
    chunks = db.scalars(select(ObjectChunk)).all()
    for chunk in chunks:
        obj = chunk.object
        active = db.scalar(
            select(func.count())
            .select_from(ChunkAssignment)
            .where(
                ChunkAssignment.chunk_id == chunk.id,
                ChunkAssignment.status.in_([AssignmentStatus.pending, AssignmentStatus.active]),
            )
        )
        if (active or 0) < obj.replica_count:
            if enqueue_chunk_rebuild(db, chunk.id, f"under_replicated {active}/{obj.replica_count}"):
                enqueued += 1
    return enqueued


def process_rebuild_queue(db: Session, limit: int = 50) -> dict:
    tasks = db.scalars(
        select(RebuildTask)
        .where(RebuildTask.status == RebuildTaskStatus.pending)
        .order_by(RebuildTask.created_at.asc())
        .limit(limit)
    ).all()
    completed = failed = 0
    for task in tasks:
        chunk = db.get(ObjectChunk, task.chunk_id)
        if chunk is None:
            task.status = RebuildTaskStatus.failed
            task.completed_at = datetime.utcnow()
            failed += 1
            continue
        obj = chunk.object
        active = db.scalar(
            select(func.count())
            .select_from(ChunkAssignment)
            .where(
                ChunkAssignment.chunk_id == chunk.id,
                ChunkAssignment.status.in_([AssignmentStatus.pending, AssignmentStatus.active]),
            )
        )
        need = max(0, obj.replica_count - (active or 0))
        if need > 0:
            assign_replicas_for_chunk(db, chunk, need)
        task.status = RebuildTaskStatus.completed
        task.completed_at = datetime.utcnow()
        completed += 1
    return {"processed": len(tasks), "completed": completed, "failed": failed}


def on_assignments_wiped(db: Session, chunk_ids: set[str], reason: str) -> None:
    for chunk_id in chunk_ids:
        enqueue_chunk_rebuild(db, chunk_id, reason)