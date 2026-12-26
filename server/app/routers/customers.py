import secrets
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.database import get_db
from app.deps.customers import get_customer
from app.models import Customer, CustomerFleetDevice, StorageBucket, TermsAcceptanceAudit
from app.schemas import (
    BucketCreate,
    CustomerOnboardRequest,
    EmailVerifyRequest,
    FleetEnrollTokenCreate,
    FleetEnrollTokenResponse,
)
from app.security import hash_token
from app.services.customer_keys import audit_key_action, list_key_audit, rotate_api_key
from app.services.email_verify import issue_verification_token, send_verification_email, verify_customer_email
from app.services.fleet import create_enrollment_token, fleet_device_snapshot
from app.services.metering import estimate_monthly_invoice_cents

router = APIRouter(prefix="/api/v1/customers", tags=["customers"])


@router.post("/onboard")
def onboard_customer(body: CustomerOnboardRequest, request: Request, db: Session = Depends(get_db)):
    if not settings.customer_self_registration_enabled:
        raise HTTPException(status_code=404, detail="Not found")
    if not body.terms_accepted:
        raise HTTPException(status_code=400, detail="Terms must be accepted")
    if body.contact_email:
        existing = db.scalar(select(Customer).where(Customer.contact_email == body.contact_email))
        if existing:
            raise HTTPException(status_code=409, detail="Organization already registered with this email")

    api_key = secrets.token_urlsafe(24)
    now = datetime.utcnow()
    customer = Customer(
        name=body.company_name,
        company_name=body.company_name,
        contact_email=body.contact_email,
        api_key_hash=hash_token(api_key),
        terms_accepted_at=now,
        onboarded_at=now,
    )
    db.add(customer)
    db.flush()
    forwarded_for = request.headers.get("x-forwarded-for")
    ip_address = forwarded_for.split(",")[0].strip() if forwarded_for else (request.client.host if request.client else None)
    db.add(TermsAcceptanceAudit(
        subject_type="customer",
        subject_id=customer.id,
        document_type="customer_agreement",
        document_version="customer-v1",
        accepted_at=now,
        ip_address=ip_address,
        user_agent=request.headers.get("user-agent"),
    ))
    if body.initial_bucket:
        bucket = StorageBucket(customer_id=customer.id, name=body.initial_bucket, tier="edge_standard")
        db.add(bucket)
    audit_key_action(db, customer.id, "created", request)
    verify_token = issue_verification_token(db, customer)
    if customer.contact_email:
        send_verification_email(customer, verify_token)
    db.commit()
    db.refresh(customer)
    return {
        "customer_id": customer.id,
        "company_name": customer.company_name,
        "api_key": api_key,
        "message": "Store API key securely; it is shown only once.",
        "dashboard_url": "/app/company",
        "email_verification_sent": bool(customer.contact_email),
    }


@router.get("/me")
def customer_profile(customer: Customer = Depends(get_customer)):
    return {
        "customer_id": customer.id,
        "company_name": customer.company_name or customer.name,
        "contact_email": customer.contact_email,
        "onboarded_at": customer.onboarded_at.isoformat() if customer.onboarded_at else None,
        "terms_accepted_at": customer.terms_accepted_at.isoformat() if customer.terms_accepted_at else None,
        "email_verified": customer.email_verified_at is not None,
        "billing_status": customer.billing_status,
    }


@router.post("/me/rotate-api-key")
def rotate_customer_api_key(
    request: Request,
    customer: Customer = Depends(get_customer),
    db: Session = Depends(get_db),
):
    api_key = rotate_api_key(db, customer, request)
    db.commit()
    return {
        "api_key": api_key,
        "message": "Previous API key is invalid immediately. Store the new key securely.",
    }


@router.get("/me/api-key-audit")
def api_key_audit(customer: Customer = Depends(get_customer), db: Session = Depends(get_db)):
    return {"events": list_key_audit(db, customer.id)}


@router.post("/me/send-verification-email")
def resend_verification_email(customer: Customer = Depends(get_customer), db: Session = Depends(get_db)):
    if not customer.contact_email:
        raise HTTPException(status_code=400, detail="No contact email on file")
    if customer.email_verified_at:
        return {"ok": True, "message": "Email already verified"}
    token = issue_verification_token(db, customer)
    send_verification_email(customer, token)
    db.commit()
    return {"ok": True, "message": "Verification email sent (see server logs in development)"}


@router.post("/verify-email")
def verify_email(body: EmailVerifyRequest, db: Session = Depends(get_db)):
    from sqlalchemy import select

    from app.security import hash_token

    token_hash = hash_token(body.token)
    customer = db.scalar(select(Customer).where(Customer.email_verify_token_hash == token_hash))
    if customer is None or not verify_customer_email(db, customer, body.token):
        raise HTTPException(status_code=400, detail="Invalid or expired verification token")
    db.commit()
    return {"ok": True, "customer_id": customer.id}


@router.get("/me/usage-estimate")
def usage_estimate(customer: Customer = Depends(get_customer), db: Session = Depends(get_db)):
    return estimate_monthly_invoice_cents(db, customer.id)


@router.get("/me/buckets")
def list_buckets(customer: Customer = Depends(get_customer), db: Session = Depends(get_db)):
    buckets = db.scalars(select(StorageBucket).where(StorageBucket.customer_id == customer.id)).all()
    return [{"id": b.id, "name": b.name, "tier": b.tier} for b in buckets]


@router.post("/me/buckets")
def create_bucket(
    body: BucketCreate,
    customer: Customer = Depends(get_customer),
    db: Session = Depends(get_db),
):
    tier = "edge_standard" if settings.enforce_single_tier else body.tier
    bucket = StorageBucket(customer_id=customer.id, name=body.name, tier=tier)
    db.add(bucket)
    db.commit()
    db.refresh(bucket)
    return {"id": bucket.id, "name": bucket.name, "tier": bucket.tier}


@router.post("/me/fleet/enrollment-tokens", response_model=FleetEnrollTokenResponse)
def create_fleet_enrollment_token(
    body: FleetEnrollTokenCreate,
    customer: Customer = Depends(get_customer),
    db: Session = Depends(get_db),
):
    plain = create_enrollment_token(
        db,
        customer,
        label=body.label,
        device_type=body.device_type,
        ttl_hours=body.ttl_hours,
    )
    db.commit()
    return FleetEnrollTokenResponse(
        enrollment_token=plain,
        label=body.label,
        device_type=body.device_type,
        expires_in_hours=body.ttl_hours,
        message="Give this token to the device agent during enrollment.",
    )


@router.get("/me/fleet/devices")
def list_fleet_devices(customer: Customer = Depends(get_customer), db: Session = Depends(get_db)):
    devices = db.scalars(
        select(CustomerFleetDevice)
        .where(CustomerFleetDevice.customer_id == customer.id)
        .options(joinedload(CustomerFleetDevice.agent))
    ).all()
    return [fleet_device_snapshot(db, d) for d in devices]


@router.delete("/me/fleet/devices/{device_id}")
def remove_fleet_device(
    device_id: str,
    customer: Customer = Depends(get_customer),
    db: Session = Depends(get_db),
):
    device = db.scalar(
        select(CustomerFleetDevice).where(
            CustomerFleetDevice.id == device_id,
            CustomerFleetDevice.customer_id == customer.id,
        )
    )
    if device is None:
        raise HTTPException(status_code=404, detail="Fleet device not found")
    db.delete(device)
    db.commit()
    return {
        "ok": True,
        "removed_device_id": device_id,
        "message": "Device removed from this customer fleet; its provider account is unchanged.",
    }