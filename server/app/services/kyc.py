"""KYC provider abstraction (stub default; manual admin override remains)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Agent, KycVerification


class KycProviderError(Exception):
    pass


def start_verification(db: Session, agent: Agent) -> KycVerification:
    pending = db.scalar(
        select(KycVerification).where(
            KycVerification.agent_id == agent.id,
            KycVerification.status.in_(("pending", "review")),
        )
    )
    if pending:
        return pending

    provider = settings.kyc_provider
    external_id = f"stub-{agent.id[:8]}-{int(datetime.utcnow().timestamp())}"
    row = KycVerification(
        agent_id=agent.id,
        provider=provider,
        external_id=external_id,
        status="pending" if provider == "stub" else "review",
        detail="Awaiting provider" if provider != "stub" else "Complete stub step via host dashboard",
    )
    db.add(row)
    db.flush()
    return row


def apply_verification_status(db: Session, verification: KycVerification, status: str, *, detail: str | None = None) -> None:
    verification.status = status
    verification.updated_at = datetime.utcnow()
    if detail:
        verification.detail = detail
    agent = db.get(Agent, verification.agent_id)
    if agent and status == "approved":
        agent.kyc_verified = True
        from app.models import TrustTier

        if agent.trust_tier == TrustTier.standard:
            agent.trust_tier = TrustTier.verified


def stub_complete_verification(db: Session, verification_id: str, approve: bool) -> KycVerification:
    if settings.kyc_provider != "stub" and settings.app_env == "production":
        raise KycProviderError("Stub completion disabled outside stub provider")
    row = db.get(KycVerification, verification_id)
    if row is None:
        raise KycProviderError("Verification not found")
    apply_verification_status(db, row, "approved" if approve else "denied", detail="stub provider")
    return row


def latest_verification(db: Session, agent_id: str) -> KycVerification | None:
    return db.scalar(
        select(KycVerification)
        .where(KycVerification.agent_id == agent_id)
        .order_by(KycVerification.created_at.desc())
    )