from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Agent, Customer, LedgerEntry, PayoutEpoch, Wallet
from app.services.ledger import ensure_wallet, rolling_uptime_ratio
from app.services.metering import estimate_monthly_invoice_cents
from app.services.pricing import contribution_score, platform_split
from app.services.trust import reliability_factor, recompute_trust_tier, trust_score_multiplier


def _period_key(dt: datetime | None = None) -> str:
    dt = dt or datetime.utcnow()
    return dt.strftime("%Y-%m")


def estimate_gross_revenue_cents(db: Session) -> int:
    customers = db.scalars(select(Customer)).all()
    total_usd = 0.0
    for customer in customers:
        est = estimate_monthly_invoice_cents(db, customer.id)
        total_usd += float(est.get("estimated_usd", 0))
    return int(round(total_usd * 100))


def run_revenue_linked_settlement(db: Session) -> dict:
    """Distribute provider pool by contribution score; cap per host; vest to wallets."""
    period = _period_key()
    if db.scalar(select(PayoutEpoch).where(PayoutEpoch.period_key == period)):
        return {"skipped": True, "reason": "period already settled", "period": period}

    gross_cents = estimate_gross_revenue_cents(db)
    _, pool_cents = platform_split(gross_cents)

    agents = db.scalars(select(Agent).where(Agent.qualified_at.is_not(None))).all()
    scores: dict[str, float] = {}
    for agent in agents:
        tier = recompute_trust_tier(agent)
        uptime = agent.uptime_ratio_7d if agent.uptime_ratio_7d > 0 else rolling_uptime_ratio(db, agent.id)
        scores[agent.id] = contribution_score(
            allocated_gb=agent.allocated_gb,
            qualified=True,
            rolling_uptime_ratio=uptime,
            download_mbps=None,
            upload_mbps=None,
            region=agent.region,
            reliability_factor=reliability_factor(agent),
            trust_multiplier=trust_score_multiplier(tier),
            mobile_fairness=1.0,
        )
    total_score = sum(scores.values()) or 1.0
    distributed = 0
    for agent in agents:
        share = pool_cents * (scores[agent.id] / total_score)
        cents = int(min(share, settings.max_monthly_payout_cents_per_agent))
        if cents <= 0:
            continue
        wallet = ensure_wallet(db, agent.id)
        wallet.vested_cents += cents
        wallet.lifetime_earned_cents += cents
        wallet.last_vested_at = datetime.utcnow()
        distributed += cents
        db.add(
            LedgerEntry(
                agent_id=agent.id,
                amount_cents=cents,
                entry_type="pool_settlement",
                description=f"Revenue pool {period}",
            )
        )
    epoch = PayoutEpoch(
        period_key=period,
        gross_revenue_cents=gross_cents,
        provider_pool_cents=pool_cents,
        distributed_cents=distributed,
    )
    db.add(epoch)
    return {
        "period": period,
        "gross_revenue_cents": gross_cents,
        "provider_pool_cents": pool_cents,
        "distributed_cents": distributed,
        "agents_in_pool": len(scores),
    }