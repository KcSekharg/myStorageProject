import hmac
import secrets
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.storage_backends import get_storage_backend
from app.config import settings
from app.models import AssignmentStatus, ChunkAssignment, ProofAuditLog, StorageChallenge
from app.services.crypto import digest_range
from app.services.ledger import apply_proof_failure_penalty


def issue_challenges(db: Session, agent_id: str, max_challenges: int = 2) -> list[dict]:
    import random

    if random.random() > settings.challenge_issue_probability:
        return []

    assignments = db.scalars(
        select(ChunkAssignment)
        .where(
            ChunkAssignment.agent_id == agent_id,
            ChunkAssignment.status == AssignmentStatus.active,
        )
        .options(joinedload(ChunkAssignment.chunk))
        .limit(max_challenges)
    ).all()
    if not assignments:
        return []

    store = get_storage_backend()
    out: list[dict] = []
    for assignment in assignments:
        size = assignment.chunk.size_bytes or store.size(assignment.chunk.blob_key)
        if size <= 0:
            continue
        offset = 0 if size <= 64 else secrets.randbelow(max(1, size - 64))
        length = min(64, size - offset)
        nonce = secrets.token_hex(16)
        ch = StorageChallenge(
            assignment_id=assignment.id,
            nonce=nonce,
            byte_offset=offset,
            byte_length=length,
        )
        db.add(ch)
        db.flush()
        out.append(
            {
                "challenge_id": ch.id,
                "assignment_id": assignment.id,
                "chunk_id": assignment.chunk_id,
                "nonce": nonce,
                "byte_offset": offset,
                "byte_length": length,
            }
        )
    return out


def verify_proofs(db: Session, agent, responses: list) -> tuple[int, int]:
    if not responses:
        return 0, 0

    ids = [item.challenge_id for item in responses]
    challenges = {
        ch.id: ch
        for ch in db.scalars(
            select(StorageChallenge)
            .where(StorageChallenge.id.in_(ids))
            .options(
                joinedload(StorageChallenge.assignment).joinedload(ChunkAssignment.chunk),
            )
        ).all()
    }

    store = get_storage_backend()
    ok = fail = 0
    for item in responses:
        ch = challenges.get(item.challenge_id)
        if ch is None or ch.answered_at is not None:
            continue
        if ch.assignment.agent_id != agent.id:
            fail += 1
            continue
        blob = store.read(ch.assignment.chunk.blob_key)
        expected = digest_range(blob, ch.byte_offset, ch.byte_length, ch.nonce)
        success = hmac.compare_digest(expected, item.response_digest.lower())
        ch.answered_at = datetime.utcnow()
        ch.response_digest = item.response_digest
        ch.success = success
        if success:
            ok += 1
            db.add(
                ProofAuditLog(
                    agent_id=agent.id,
                    challenge_id=ch.id,
                    success=True,
                    penalty_cents=0,
                    detail="proof ok",
                )
            )
        else:
            fail += 1
            agent.proof_failures += 1
            penalty = apply_proof_failure_penalty(db, agent, ch.id)
            db.add(
                ProofAuditLog(
                    agent_id=agent.id,
                    challenge_id=ch.id,
                    success=False,
                    penalty_cents=penalty,
                    detail="proof mismatch",
                )
            )
    return ok, fail


def activate_pending_on_download(db: Session, assignment: ChunkAssignment) -> None:
    if assignment.status == AssignmentStatus.pending:
        assignment.status = AssignmentStatus.active
        assignment.activated_at = datetime.utcnow()


def stale_challenge_cleanup(db: Session, hours: int = 24) -> int:
    cutoff = datetime.utcnow() - timedelta(hours=hours)
    rows = db.scalars(
        select(StorageChallenge).where(
            StorageChallenge.answered_at.is_(None),
            StorageChallenge.issued_at < cutoff,
        )
    ).all()
    for row in rows:
        row.success = False
        row.answered_at = datetime.utcnow()
    return len(rows)