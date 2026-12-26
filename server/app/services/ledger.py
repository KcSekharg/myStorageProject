from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Agent, Heartbeat, LedgerEntry, Wallet
from app.services.pricing import accrual_cents_for_tick, contribution_score, mobile_fairness_factor
from app.services.trust import reliability_factor, recompute_trust_tier, trust_score_multiplier


def ensure_wallet(db: Session, agent_id: str) -> Wallet:
    wallet = db.get(Wallet, agent_id)
    if wallet is None:
        wallet = Wallet(agent_id=agent_id)
        db.add(wallet)
        db.flush()
    return wallet


def rolling_uptime_ratio(db: Session, agent_id: str, window_days: int = 7) -> float:
    since = datetime.utcnow() - timedelta(days=window_days)
    count = db.scalar(
        select(func.count())
        .select_from(Heartbeat)
        .where(
            Heartbeat.agent_id == agent_id,
            Heartbeat.recorded_at >= since,
        )
    )
    expected = (window_days * 24 * 3600) / max(settings.heartbeat_interval_seconds, 1)
    if expected <= 0:
        return 0.0
    return min(1.0, (count or 0) / expected)


def update_qualification(agent: Agent, uptime_ratio: float) -> None:
    if agent.qualified_at is not None:
        return
    if uptime_ratio >= 0.95:
        min_days = settings.min_uptime_days_for_vesting
        if agent.first_seen_at <= datetime.utcnow() - timedelta(days=min_days):
            agent.qualified_at = datetime.utcnow()


def apply_proof_failure_penalty(db: Session, agent: Agent, challenge_id: str) -> int:
    cents = settings.proof_failure_penalty_cents
    if cents <= 0:
        return 0
    wallet = ensure_wallet(db, agent.id)
    deduct = min(cents, wallet.pending_cents)
    if deduct > 0:
        wallet.pending_cents -= deduct
        db.add(
            LedgerEntry(
                agent_id=agent.id,
                amount_cents=-deduct,
                entry_type="proof_penalty",
                description=f"Proof-of-storage failure ({challenge_id})",
            )
        )
    return deduct


def accrue_from_heartbeat(
    db: Session,
    agent: Agent,
    telemetry,
    interval_seconds: int,
) -> tuple[float, int]:
    uptime_ratio = agent.uptime_ratio_7d if agent.uptime_ratio_7d > 0 else rolling_uptime_ratio(db, agent.id)
    update_qualification(agent, uptime_ratio)
    tier = recompute_trust_tier(agent)
    qualified = agent.qualified_at is not None
    mobile = mobile_fairness_factor(
        platform=agent.platform,
        on_wifi=getattr(telemetry, "on_wifi", None),
        battery_charging=getattr(telemetry, "battery_charging", None),
    )
    score = contribution_score(
        allocated_gb=agent.allocated_gb,
        qualified=qualified,
        rolling_uptime_ratio=uptime_ratio,
        download_mbps=telemetry.download_mbps,
        upload_mbps=telemetry.upload_mbps,
        region=telemetry.region or agent.region,
        reliability_factor=reliability_factor(agent),
        trust_multiplier=trust_score_multiplier(tier),
        mobile_fairness=mobile,
    )
    cents = 0 if settings.use_revenue_linked_payouts else accrual_cents_for_tick(score, interval_seconds)
    if cents > 0:
        wallet = ensure_wallet(db, agent.id)
        wallet.pending_cents += cents
        wallet.lifetime_earned_cents += cents
        db.add(
            LedgerEntry(
                agent_id=agent.id,
                amount_cents=cents,
                entry_type="accrual",
                description="Heartbeat contribution accrual",
            )
        )
    return score, cents