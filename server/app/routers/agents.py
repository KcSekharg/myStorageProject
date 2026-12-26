import json
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.deps.admin_auth import require_admin
from app.storage_backends import get_storage_backend
from app.config import settings
from app.database import get_db
from app.deps import get_current_agent
from app.models import Agent, AgentStatus, AssignmentStatus, ChunkAssignment, CustomerFleetDevice, Heartbeat, TermsAcceptanceAudit
from app.schemas import (
    AgentFleetEnrollRequest,
    AgentRegisterRequest,
    AgentRegisterResponse,
    AgentSummary,
    HeartbeatResponse,
    KycStubCompleteRequest,
    StorageAllocationUpdate,
    TelemetryPayload,
    WalletResponse,
)
from app.services.kyc import latest_verification, start_verification, stub_complete_verification
from app.services.stripe_billing import create_connect_onboarding_link
from app.services.fleet import enroll_agent_with_token, fleet_device_snapshot
from app.security import generate_agent_token, hash_password, hash_token
from app.services.ledger import accrue_from_heartbeat, ensure_wallet, rolling_uptime_ratio
from app.services.placement import assignments_for_agent
from app.services.proof_of_storage import activate_pending_on_download, issue_challenges, verify_proofs
from app.services.proof_policy import apply_proof_failure_policy
from app.services.vesting import decommission_agent, mark_offline_if_stale

router = APIRouter(prefix="/api/v1/agents", tags=["agents"])


@router.post("/register", response_model=AgentRegisterResponse)
def register_agent(body: AgentRegisterRequest, request: Request, db: Session = Depends(get_db)):
    if not body.terms_accepted:
        raise HTTPException(status_code=400, detail="Terms must be accepted")
    existing = db.scalar(select(Agent).where(Agent.email == body.email))
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    platform = (body.platform or "").lower()
    if not settings.mobile_hosts_allowed and ("ios" in platform or "android" in platform):
        raise HTTPException(status_code=403, detail="Mobile hosting disabled in this environment")

    token = generate_agent_token()
    now = datetime.utcnow()
    agent = Agent(
        email=body.email,
        password_hash=hash_password(body.password),
        token_hash=hash_token(token),
        device_fingerprint=body.device_fingerprint,
        platform=body.platform,
        status=AgentStatus.active,
        terms_accepted_at=now,
        token_issued_at=now,
        token_expires_at=now + timedelta(days=settings.agent_token_ttl_days),
    )
    db.add(agent)
    db.flush()
    forwarded_for = request.headers.get("x-forwarded-for")
    ip_address = forwarded_for.split(",")[0].strip() if forwarded_for else (request.client.host if request.client else None)
    db.add(TermsAcceptanceAudit(
        subject_type="agent",
        subject_id=agent.id,
        document_type="host_terms",
        document_version="host-v1",
        accepted_at=now,
        ip_address=ip_address,
        user_agent=request.headers.get("user-agent"),
    ))
    ensure_wallet(db, agent.id)
    db.commit()
    db.refresh(agent)
    return AgentRegisterResponse(agent_id=agent.id, agent_token=token)


@router.get("/me", response_model=AgentSummary)
def get_me(agent: Agent = Depends(get_current_agent)):
    return AgentSummary(
        id=agent.id,
        email=agent.email,
        status=agent.status.value,
        trust_tier=agent.trust_tier.value,
        region=agent.region,
        allocated_gb=agent.allocated_gb,
        last_heartbeat_at=agent.last_heartbeat_at,
        qualified_at=agent.qualified_at,
        proof_failures=agent.proof_failures,
        token_expires_at=agent.token_expires_at,
    )


@router.patch("/me/storage")
def update_storage(
    body: StorageAllocationUpdate,
    agent: Agent = Depends(get_current_agent),
    db: Session = Depends(get_db),
):
    agent.allocated_gb = body.allocated_gb
    db.commit()
    return {"ok": True, "allocated_gb": agent.allocated_gb}


@router.post("/me/decommission")
def decommission(agent: Agent = Depends(get_current_agent), db: Session = Depends(get_db)):
    result = decommission_agent(db, agent)
    db.commit()
    return {"ok": True, **result}


@router.get("/me/assignments/{assignment_id}/blob")
def download_assignment_blob(
    assignment_id: str,
    agent: Agent = Depends(get_current_agent),
    db: Session = Depends(get_db),
):
    assignment = db.scalar(
        select(ChunkAssignment)
        .where(ChunkAssignment.id == assignment_id)
        .options(joinedload(ChunkAssignment.chunk))
    )
    if assignment is None or assignment.agent_id != agent.id:
        raise HTTPException(status_code=404, detail="Assignment not found")
    activate_pending_on_download(db, assignment)
    db.commit()
    data = get_storage_backend().read(assignment.chunk.blob_key)
    return Response(content=data, media_type="application/octet-stream")


@router.post("/me/heartbeat", response_model=HeartbeatResponse)
def heartbeat(
    body: TelemetryPayload,
    agent: Agent = Depends(get_current_agent),
    db: Session = Depends(get_db),
):
    if body.region:
        agent.region = body.region

    hb = Heartbeat(
        agent_id=agent.id,
        battery_percent=body.battery_percent,
        battery_charging=body.battery_charging,
        storage_free_gb=body.storage_free_gb,
        storage_total_gb=body.storage_total_gb,
        latency_ms=body.latency_ms,
        download_mbps=body.download_mbps,
        upload_mbps=body.upload_mbps,
        public_ip=body.public_ip,
        region=body.region,
        network_type=body.network_type,
        on_wifi=body.on_wifi,
        permissions_json=json.dumps(body.permissions),
    )
    db.add(hb)
    agent.last_heartbeat_at = datetime.utcnow()
    agent.uptime_ratio_7d = rolling_uptime_ratio(db, agent.id)
    if agent.status in (AgentStatus.pending, AgentStatus.offline):
        agent.status = AgentStatus.active

    proofs_ok, proofs_fail = verify_proofs(db, agent, body.proof_responses)
    warnings = apply_proof_failure_policy(db, agent)
    score, cents = accrue_from_heartbeat(db, agent, body, settings.heartbeat_interval_seconds)
    challenges = issue_challenges(db, agent.id)

    db.commit()

    return HeartbeatResponse(
        ok=True,
        agent_status=agent.status.value,
        trust_tier=agent.trust_tier.value,
        uptime_qualified=agent.qualified_at is not None,
        score_snapshot=round(score, 4),
        accrual_cents_this_tick=cents,
        assignments=assignments_for_agent(db, agent),
        challenges=challenges,
        proofs_verified=proofs_ok,
        proofs_failed=proofs_fail,
        warnings=warnings,
    )


@router.patch("/me/client-cert")
def register_client_cert(
    sha256_fingerprint: str,
    agent: Agent = Depends(get_current_agent),
    db: Session = Depends(get_db),
):
    agent.client_cert_sha256 = sha256_fingerprint.lower().strip()
    db.commit()
    return {"ok": True, "client_cert_sha256": agent.client_cert_sha256}


@router.post("/me/rotate-token")
def rotate_token(agent: Agent = Depends(get_current_agent), db: Session = Depends(get_db)):
    token = generate_agent_token()
    now = datetime.utcnow()
    agent.token_hash = hash_token(token)
    agent.token_issued_at = now
    agent.token_expires_at = now + timedelta(days=settings.agent_token_ttl_days)
    db.commit()
    return {"agent_token": token, "expires_at": agent.token_expires_at.isoformat()}


@router.get("/me/score-breakdown")
def score_breakdown(agent: Agent = Depends(get_current_agent), db: Session = Depends(get_db)):
    uptime_ratio = rolling_uptime_ratio(db, agent.id)
    return {
        "allocated_gb": agent.allocated_gb,
        "uptime_ratio_7d": round(uptime_ratio, 4),
        "qualified": agent.qualified_at is not None,
        "region": agent.region,
        "trust_tier": agent.trust_tier.value,
        "proof_failures": agent.proof_failures,
        "revenue_linked_payouts": settings.use_revenue_linked_payouts,
    }


@router.get("/me/device")
def get_device(agent: Agent = Depends(get_current_agent), db: Session = Depends(get_db)):
    fleet_row = db.scalar(select(CustomerFleetDevice).where(CustomerFleetDevice.agent_id == agent.id))
    latest = db.scalar(
        select(Heartbeat).where(Heartbeat.agent_id == agent.id).order_by(Heartbeat.recorded_at.desc()).limit(1)
    )
    pending = db.scalar(
        select(func.count())
        .select_from(ChunkAssignment)
        .where(
            ChunkAssignment.agent_id == agent.id,
            ChunkAssignment.status == AssignmentStatus.pending,
        )
    )
    active = db.scalar(
        select(func.count())
        .select_from(ChunkAssignment)
        .where(
            ChunkAssignment.agent_id == agent.id,
            ChunkAssignment.status == AssignmentStatus.active,
        )
    )
    payload = {
        "agent_id": agent.id,
        "email": agent.email,
        "platform": agent.platform,
        "device_fingerprint": agent.device_fingerprint,
        "status": agent.status.value,
        "trust_tier": agent.trust_tier.value,
        "region": agent.region,
        "allocated_gb": agent.allocated_gb,
        "client_cert_sha256": agent.client_cert_sha256,
        "token_expires_at": agent.token_expires_at.isoformat() if agent.token_expires_at else None,
        "assignments": {"pending": pending or 0, "active": active or 0},
        "fleet": None,
        "last_heartbeat": None,
    }
    if fleet_row:
        payload["fleet"] = {
            "device_label": fleet_row.device_label,
            "device_type": fleet_row.device_type,
            "organization_enrolled_at": fleet_row.enrolled_at.isoformat(),
        }
    if latest:
        payload["last_heartbeat"] = {
            "at": latest.recorded_at.isoformat(),
            "storage_free_gb": latest.storage_free_gb,
            "storage_total_gb": latest.storage_total_gb,
            "latency_ms": latest.latency_ms,
            "download_mbps": latest.download_mbps,
            "upload_mbps": latest.upload_mbps,
            "on_wifi": latest.on_wifi,
            "network_type": latest.network_type,
            "battery_percent": latest.battery_percent,
        }
    return payload


@router.post("/me/fleet/enroll")
def enroll_fleet(
    body: AgentFleetEnrollRequest,
    agent: Agent = Depends(get_current_agent),
    db: Session = Depends(get_db),
):
    device = enroll_agent_with_token(
        db,
        agent,
        enrollment_token=body.enrollment_token,
        device_label=body.device_label,
        external_device_id=body.external_device_id,
    )
    db.commit()
    return fleet_device_snapshot(db, device)


@router.post("/me/kyc/start")
def kyc_start(agent: Agent = Depends(get_current_agent), db: Session = Depends(get_db)):
    row = start_verification(db, agent)
    db.commit()
    return {
        "verification_id": row.id,
        "provider": row.provider,
        "status": row.status,
        "detail": row.detail,
    }


@router.get("/me/kyc/status")
def kyc_status(agent: Agent = Depends(get_current_agent), db: Session = Depends(get_db)):
    row = latest_verification(db, agent.id)
    return {
        "kyc_verified": agent.kyc_verified,
        "verification": None
        if row is None
        else {
            "verification_id": row.id,
            "provider": row.provider,
            "status": row.status,
            "detail": row.detail,
            "updated_at": row.updated_at.isoformat(),
        },
    }


@router.post("/me/kyc/stub-complete")
def kyc_stub_complete(
    body: KycStubCompleteRequest,
    agent: Agent = Depends(get_current_agent),
    db: Session = Depends(get_db),
):
    row = latest_verification(db, agent.id)
    if row is None or row.id != body.verification_id:
        raise HTTPException(status_code=404, detail="Verification not found for this agent")
    try:
        stub_complete_verification(db, body.verification_id, body.approve)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    db.commit()
    db.refresh(agent)
    return {"kyc_verified": agent.kyc_verified, "status": "approved" if body.approve else "denied"}


@router.post("/me/payout/connect-link")
def payout_connect_link(agent: Agent = Depends(get_current_agent), db: Session = Depends(get_db)):
    try:
        result = create_connect_onboarding_link(db, agent.id, agent.email)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    db.commit()
    return result


@router.get("/me/wallet", response_model=WalletResponse)
def get_wallet(agent: Agent = Depends(get_current_agent), db: Session = Depends(get_db)):
    wallet = ensure_wallet(db, agent.id)
    qualified = agent.qualified_at is not None
    return WalletResponse(
        agent_id=agent.id,
        currency=wallet.currency,
        pending_cents=wallet.pending_cents,
        vested_cents=wallet.vested_cents,
        forfeited_cents=wallet.forfeited_cents,
        lifetime_earned_cents=wallet.lifetime_earned_cents,
        withdrawal_available=qualified and wallet.vested_cents > 0,
    )


@router.post("/internal/stale-sweep")
def stale_sweep(
    db: Session = Depends(get_db),
    _: None = Depends(require_admin),
):
    """Mark long-silent agents offline and forfeit pending (call from cron)."""
    cutoff = datetime.utcnow() - timedelta(minutes=settings.agent_offline_grace_minutes)
    agents = db.scalars(
        select(Agent).where(
            Agent.status == AgentStatus.active,
            Agent.last_heartbeat_at.is_not(None),
            Agent.last_heartbeat_at < cutoff,
        )
    ).all()
    from app.services.rebuild import process_rebuild_queue, scan_under_replicated_chunks

    n = sum(1 for a in agents if mark_offline_if_stale(db, a, settings.agent_offline_grace_minutes))
    enqueued = scan_under_replicated_chunks(db)
    rebuild = process_rebuild_queue(db)
    db.commit()
    return {"agents_marked_offline": n, "rebuild_enqueued": enqueued, "rebuild": rebuild}