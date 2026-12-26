"""Customer email verification (logs in dev; wire ESP in production)."""

from __future__ import annotations

import logging
import secrets
from datetime import datetime

from sqlalchemy.orm import Session

from app.config import settings
from app.models import Customer
from app.security import hash_token

logger = logging.getLogger("crowdstorage.email")


def issue_verification_token(db: Session, customer: Customer) -> str:
    token = secrets.token_urlsafe(32)
    customer.email_verify_token_hash = hash_token(token)
    db.flush()
    return token


def send_verification_email(customer: Customer, token: str) -> None:
    verify_url = f"{settings.app_public_url.rstrip('/')}/api/v1/customers/verify-email"
    body = (
        f"Verify your CrowdStorage account for {customer.company_name or customer.name}.\n\n"
        f"POST {verify_url}\n"
        f'JSON: {{"token": "{token}"}}\n'
    )
    logger.info(
        "email.verification to=%s from=%s subject=Verify your CrowdStorage account\n%s",
        customer.contact_email,
        settings.email_from,
        body,
    )


def verify_customer_email(db: Session, customer: Customer, raw_token: str) -> bool:
    if not customer.email_verify_token_hash:
        return False
    if hash_token(raw_token) != customer.email_verify_token_hash:
        return False
    customer.email_verified_at = datetime.utcnow()
    customer.email_verify_token_hash = None
    db.flush()
    return True