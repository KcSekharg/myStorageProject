from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Agent, AgentStatus, LedgerEntry, Wallet
from app.services.placement import wipe_agent_assignments
from app.services.rebuild import on_assignments_wiped


def run_monthly_vesting(db: Session) -> dict:
    """Move pending → vested for qualified, non-decommissioned agents."""
    agents = db.scalars(select(Agent).where(Agent.status.in_([AgentStatus.active, AgentStatus.offline]))).all()
    total_vested = 0
    count = 0
    for agent in agents:
        if agent.qualified_at is None:
            continue
        wallet = db.get(Wallet, agent.id)
        if wallet is None or wallet.pending_cents <= 0:
            continue
        amount = wallet.pending_cents
        wallet.pending_cents = 0
        wallet.vested_cents += amount
        wallet.last_vested_at = datetime.utcnow()
        db.add(
            LedgerEntry(
                agent_id=agent.id,
                amount_cents=amount,
                entry_type="vest",
                description="Monthly vesting epoch",
            )
        )
        total_vested += amount
        count += 1
    return {"agents_vested": count, "total_cents_vested": total_vested}


def forfeit_pending(db: Session, agent: Agent, reason: str) -> int:
    wallet = db.get(Wallet, agent.id)
    if wallet is None or wallet.pending_cents <= 0:
        return 0
    amount = wallet.pending_cents
    wallet.pending_cents = 0
    wallet.forfeited_cents += amount
    db.add(
        LedgerEntry(
            agent_id=agent.id,
            amount_cents=-amount,
            entry_type="forfeit",
            description=reason,
        )
    )
    return amount


def decommission_agent(db: Session, agent: Agent) -> dict:
    forfeited = forfeit_pending(db, agent, "Agent decommissioned — unvested balance forfeited")
    wiped, chunk_ids = wipe_agent_assignments(db, agent)
    on_assignments_wiped(db, chunk_ids, "agent decommissioned")
    agent.status = AgentStatus.decommissioned
    agent.decommissioned_at = datetime.utcnow()
    return {"forfeited_cents": forfeited, "assignments_wiped": wiped}


def mark_offline_if_stale(db: Session, agent: Agent, stale_minutes: int = 30) -> bool:
    if agent.last_heartbeat_at is None:
        return False
    delta = datetime.utcnow() - agent.last_heartbeat_at
    if delta.total_seconds() > stale_minutes * 60 and agent.status == AgentStatus.active:
        agent.status = AgentStatus.offline
        forfeit_pending(db, agent, "Missed heartbeat window — pending forfeited")
        return True
    return False