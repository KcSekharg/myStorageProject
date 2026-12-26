from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.database import get_db
from app.deps.admin_auth import require_admin
from app.models import Agent, AgentStatus, CustomerFleetDevice, Heartbeat, TermsAcceptanceAudit, TrustTier
from app.schemas import AgentSummary
from app.services.content_policy import block_hash
from app.services.maintenance import prune_old_heartbeats
from app.models import ProofAuditLog
from app.services.metrics import leadership_metrics, unit_economics
from app.services.prometheus_export import render_metrics
from app.services.placement import wipe_agent_assignments
from app.services.pricing import CUSTOMER_TIERS, REGION_MULTIPLIERS
from app.services.proof_of_storage import stale_challenge_cleanup
from app.services.rebuild import on_assignments_wiped, process_rebuild_queue, scan_under_replicated_chunks
from app.services.dek_rewrap import rewrap_object_deks
from app.services.revenue_pool import run_revenue_linked_settlement
from app.services.fleet import fleet_device_snapshot
from app.services.vesting import forfeit_pending, run_monthly_vesting

router = APIRouter(
    prefix="/api/v1/admin",
    tags=["admin"],
    dependencies=[Depends(require_admin)],
)


@router.get("/iot/devices")
def platform_iot_devices(db: Session = Depends(get_db)):
    """Platform-wide IoT / edge device registry (enrolled fleet + marketplace agents)."""
    fleet = db.scalars(select(CustomerFleetDevice).options(joinedload(CustomerFleetDevice.agent))).all()
    enrolled = {d.agent_id: fleet_device_snapshot(db, d) for d in fleet}
    agents = db.scalars(select(Agent)).all()
    rows = []
    for agent in agents:
        base = {
            "agent_id": agent.id,
            "email": agent.email,
            "platform": agent.platform,
            "status": agent.status.value,
            "region": agent.region,
            "allocated_gb": agent.allocated_gb,
            "last_heartbeat_at": agent.last_heartbeat_at.isoformat() if agent.last_heartbeat_at else None,
            "enrolled_to_customer": agent.id in enrolled,
        }
        if agent.id in enrolled:
            base["fleet"] = enrolled[agent.id]
        rows.append(base)
    return {"device_count": len(rows), "enrolled_count": len(enrolled), "devices": rows}


@router.get("/agents", response_model=list[AgentSummary])
def list_agents(db: Session = Depends(get_db)):
    agents = db.scalars(select(Agent)).all()
    return [
        AgentSummary(
            id=a.id,
            email=a.email,
            status=a.status.value,
            trust_tier=a.trust_tier.value,
            region=a.region,
            allocated_gb=a.allocated_gb,
            last_heartbeat_at=a.last_heartbeat_at,
            qualified_at=a.qualified_at,
            proof_failures=a.proof_failures,
        )
        for a in agents
    ]


@router.get("/metrics")
def admin_metrics(db: Session = Depends(get_db)):
    return leadership_metrics(db)


@router.get("/metrics/prometheus", response_class=PlainTextResponse)
def admin_metrics_prometheus(db: Session = Depends(get_db)):
    return PlainTextResponse(render_metrics(db), media_type="text/plain; version=0.0.4")


@router.get("/unit-economics")
def admin_unit_economics(db: Session = Depends(get_db)):
    return unit_economics(db)


@router.get("/proof-audit")
def proof_audit_log(db: Session = Depends(get_db), limit: int = 100):
    rows = db.scalars(select(ProofAuditLog).order_by(ProofAuditLog.created_at.desc()).limit(limit)).all()
    return [
        {
            "id": r.id,
            "agent_id": r.agent_id,
            "challenge_id": r.challenge_id,
            "success": r.success,
            "penalty_cents": r.penalty_cents,
            "detail": r.detail,
            "at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/terms-acceptance")
def terms_acceptance_audit(db: Session = Depends(get_db), limit: int = 100):
    rows = db.scalars(
        select(TermsAcceptanceAudit)
        .order_by(TermsAcceptanceAudit.accepted_at.desc())
        .limit(limit)
    ).all()
    return [
        {
            "id": r.id,
            "subject_type": r.subject_type,
            "subject_id": r.subject_id,
            "document_type": r.document_type,
            "document_version": r.document_version,
            "accepted_at": r.accepted_at.isoformat(),
            "ip_address": r.ip_address,
            "user_agent": r.user_agent,
        }
        for r in rows
    ]


@router.post("/agents/{agent_id}/kyc-verify")
def verify_kyc(agent_id: str, db: Session = Depends(get_db)):
    agent = db.get(Agent, agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    agent.kyc_verified = True
    if agent.trust_tier == TrustTier.standard:
        agent.trust_tier = TrustTier.verified
    db.commit()
    return {"ok": True, "trust_tier": agent.trust_tier.value}


@router.post("/agents/{agent_id}/suspend")
def suspend_agent(agent_id: str, db: Session = Depends(get_db)):
    agent = db.get(Agent, agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    forfeited = forfeit_pending(db, agent, "Suspended — policy violation")
    wiped, chunk_ids = wipe_agent_assignments(db, agent_id)
    on_assignments_wiped(db, chunk_ids, "agent suspended")
    agent.status = AgentStatus.suspended
    db.commit()
    return {"ok": True, "forfeited_cents": forfeited, "assignments_wiped": wiped}


@router.post("/content/block")
def block_content(sha256: str, reason: str, db: Session = Depends(get_db)):
    block_hash(db, sha256.lower(), reason)
    db.commit()
    return {"ok": True}


@router.post("/rebuild/scan")
def rebuild_scan(db: Session = Depends(get_db)):
    enqueued = scan_under_replicated_chunks(db)
    db.commit()
    return {"enqueued": enqueued}


@router.post("/rebuild/process")
def rebuild_process(db: Session = Depends(get_db)):
    result = process_rebuild_queue(db)
    db.commit()
    return result


@router.post("/kms/rewrap-deks")
def kms_rewrap_deks(db: Session = Depends(get_db), limit: int = 200):
    result = rewrap_object_deks(db, limit=limit)
    db.commit()
    return result


@router.post("/ledger/vest-month")
def vest_month(db: Session = Depends(get_db)):
    pool = {}
    if settings.use_revenue_linked_payouts:
        pool = run_revenue_linked_settlement(db)
    result = run_monthly_vesting(db)
    stale_challenge_cleanup(db)
    db.commit()
    pruned = prune_old_heartbeats()
    return {**result, **pool, "heartbeats_pruned": pruned}


@router.post("/maintenance/prune-heartbeats")
def prune_heartbeats():
    return {"heartbeats_pruned": prune_old_heartbeats()}


@router.get("/telemetry/latest")
def latest_telemetry(db: Session = Depends(get_db)):
    rows = db.scalars(select(Heartbeat).order_by(Heartbeat.recorded_at.desc()).limit(20)).all()
    return [
        {
            "agent_id": r.agent_id,
            "at": r.recorded_at.isoformat(),
            "region": r.region,
            "latency_ms": r.latency_ms,
            "download_mbps": r.download_mbps,
            "upload_mbps": r.upload_mbps,
            "storage_free_gb": r.storage_free_gb,
            "battery_percent": r.battery_percent,
            "on_wifi": r.on_wifi,
        }
        for r in rows
    ]


@router.get("/pricing/catalog")
def pricing_catalog():
    tiers = CUSTOMER_TIERS
    if settings.enforce_single_tier:
        tiers = {"edge_standard": CUSTOMER_TIERS["edge_standard"]}
    return {
        "customer_tiers": tiers,
        "region_multipliers": REGION_MULTIPLIERS,
        "platform_fee_rate": settings.platform_fee_rate,
        "partner_reserve_rate": settings.partner_reserve_rate,
        "min_uptime_days_for_vesting": settings.min_uptime_days_for_vesting,
        "agent_offline_grace_minutes": settings.agent_offline_grace_minutes,
        "app_env": settings.app_env,
        "revenue_linked_payouts": settings.use_revenue_linked_payouts,
        "max_monthly_payout_cents_per_agent": settings.max_monthly_payout_cents_per_agent,
    }