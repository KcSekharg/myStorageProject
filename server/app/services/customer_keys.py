"""Customer API key rotation and audit."""

from __future__ import annotations

import secrets
from datetime import datetime

from fastapi import Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Customer, CustomerApiKeyAudit
from app.security import hash_token


def client_meta(request: Request) -> tuple[str | None, str | None]:
    forwarded_for = request.headers.get("x-forwarded-for")
    ip_address = forwarded_for.split(",")[0].strip() if forwarded_for else (request.client.host if request.client else None)
    return ip_address, request.headers.get("user-agent")


def audit_key_action(
    db: Session,
    customer_id: str,
    action: str,
    request: Request | None = None,
) -> None:
    ip_address, user_agent = (None, None)
    if request is not None:
        ip_address, user_agent = client_meta(request)
    db.add(
        CustomerApiKeyAudit(
            customer_id=customer_id,
            action=action,
            ip_address=ip_address,
            user_agent=user_agent,
        )
    )


def rotate_api_key(db: Session, customer: Customer, request: Request | None = None) -> str:
    api_key = secrets.token_urlsafe(24)
    customer.api_key_hash = hash_token(api_key)
    audit_key_action(db, customer.id, "rotated", request)
    db.flush()
    return api_key


def list_key_audit(db: Session, customer_id: str, limit: int = 20) -> list[dict]:
    rows = db.scalars(
        select(CustomerApiKeyAudit)
        .where(CustomerApiKeyAudit.customer_id == customer_id)
        .order_by(CustomerApiKeyAudit.created_at.desc())
        .limit(limit)
    ).all()
    return [
        {
            "action": r.action,
            "created_at": r.created_at.isoformat(),
            "ip_address": r.ip_address,
        }
        for r in rows
    ]