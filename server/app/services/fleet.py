import secrets
from datetime import datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Agent, Customer, CustomerFleetDevice, FleetEnrollmentToken
from app.security import hash_token


def create_enrollment_token(
    db: Session,
    customer: Customer,
    *,
    label: str | None,
    device_type: str,
    ttl_hours: int = 72,
) -> str:
    plain = secrets.token_urlsafe(24)
    row = FleetEnrollmentToken(
        customer_id=customer.id,
        token_hash=hash_token(plain),
        label=label,
        device_type=device_type,
        expires_at=datetime.utcnow() + timedelta(hours=ttl_hours),
    )
    db.add(row)
    db.flush()
    return plain


def enroll_agent_with_token(
    db: Session,
    agent: Agent,
    *,
    enrollment_token: str,
    device_label: str | None,
    external_device_id: str | None,
) -> CustomerFleetDevice:
    token_hash = hash_token(enrollment_token.strip())
    tok = db.scalar(select(FleetEnrollmentToken).where(FleetEnrollmentToken.token_hash == token_hash))
    if tok is None:
        raise HTTPException(status_code=404, detail="Invalid enrollment token")
    if tok.used_at is not None:
        raise HTTPException(status_code=409, detail="Enrollment token already used")
    if tok.expires_at < datetime.utcnow():
        raise HTTPException(status_code=410, detail="Enrollment token expired")

    existing = db.scalar(
        select(CustomerFleetDevice).where(
            CustomerFleetDevice.customer_id == tok.customer_id,
            CustomerFleetDevice.agent_id == agent.id,
        )
    )
    if existing:
        raise HTTPException(status_code=409, detail="Agent already enrolled in this organization")

    label = device_label or tok.label or f"device-{agent.id[:8]}"
    device = CustomerFleetDevice(
        customer_id=tok.customer_id,
        agent_id=agent.id,
        device_label=label,
        device_type=tok.device_type,
        external_device_id=external_device_id,
    )
    db.add(device)
    tok.used_at = datetime.utcnow()
    tok.agent_id = agent.id
    return device


def fleet_device_snapshot(db: Session, device: CustomerFleetDevice) -> dict:
    from sqlalchemy import func

    from app.models import AssignmentStatus, ChunkAssignment, Heartbeat

    agent = device.agent or db.get(Agent, device.agent_id)
    if agent is None:
        return {"device_id": device.id, "error": "agent missing"}

    latest = db.scalar(
        select(Heartbeat)
        .where(Heartbeat.agent_id == agent.id)
        .order_by(Heartbeat.recorded_at.desc())
        .limit(1)
    )
    active_chunks = db.scalar(
        select(func.count())
        .select_from(ChunkAssignment)
        .where(
            ChunkAssignment.agent_id == agent.id,
            ChunkAssignment.status == AssignmentStatus.active,
        )
    )
    return {
        "device_id": device.id,
        "device_label": device.device_label,
        "device_type": device.device_type,
        "external_device_id": device.external_device_id,
        "enrolled_at": device.enrolled_at.isoformat(),
        "agent_id": agent.id,
        "agent_email": agent.email,
        "platform": agent.platform,
        "status": agent.status.value,
        "region": agent.region,
        "allocated_gb": agent.allocated_gb,
        "last_heartbeat_at": agent.last_heartbeat_at.isoformat() if agent.last_heartbeat_at else None,
        "active_chunk_assignments": active_chunks or 0,
        "telemetry": {
            "storage_free_gb": latest.storage_free_gb if latest else None,
            "storage_total_gb": latest.storage_total_gb if latest else None,
            "latency_ms": latest.latency_ms if latest else None,
            "on_wifi": latest.on_wifi if latest else None,
            "network_type": latest.network_type if latest else None,
        }
        if latest
        else None,
    }