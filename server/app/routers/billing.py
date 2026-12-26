"""Stripe billing hooks (live when STRIPE_API_KEY + STRIPE_WEBHOOK_SECRET are set)."""

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.deps.admin_auth import require_admin
from app.deps.customers import get_customer
from app.models import BillingDispute, Customer, CustomerInvoice
from app.services.metering import estimate_monthly_invoice_cents
from app.services.stripe_billing import (
    create_invoice_draft,
    current_period_key,
    handle_stripe_event,
    stripe_live,
)

router = APIRouter(prefix="/api/v1/billing", tags=["billing"])


@router.get("/status")
def billing_status(_: None = Depends(require_admin)):
    return {
        "stripe_configured": bool(settings.stripe_api_key),
        "webhook_configured": bool(settings.stripe_webhook_secret),
        "mode": "live" if stripe_live() else "stub",
        "publishable_key_configured": bool(settings.stripe_publishable_key),
    }


@router.get("/customers/me")
def customer_billing_summary(customer: Customer = Depends(get_customer), db: Session = Depends(get_db)):
    invoices = db.scalars(
        select(CustomerInvoice)
        .where(CustomerInvoice.customer_id == customer.id)
        .order_by(CustomerInvoice.created_at.desc())
        .limit(12)
    ).all()
    return {
        "billing_status": customer.billing_status,
        "stripe_customer_id": customer.stripe_customer_id,
        "email_verified": customer.email_verified_at is not None,
        "usage_estimate": estimate_monthly_invoice_cents(db, customer.id),
        "invoices": [
            {
                "id": inv.id,
                "period_key": inv.period_key,
                "amount_cents": inv.amount_cents,
                "status": inv.status,
                "stripe_invoice_id": inv.stripe_invoice_id,
                "paid_at": inv.paid_at.isoformat() if inv.paid_at else None,
            }
            for inv in invoices
        ],
    }


@router.post("/stripe/webhook")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    if not settings.stripe_webhook_secret:
        raise HTTPException(status_code=503, detail="Stripe webhook not configured")
    body = await request.body()
    stripe_signature = request.headers.get("Stripe-Signature")
    try:
        import stripe  # type: ignore

        stripe.api_key = settings.stripe_api_key
        event = stripe.Webhook.construct_event(body, stripe_signature, settings.stripe_webhook_secret)
    except ImportError as exc:
        raise HTTPException(status_code=503, detail="Install stripe package for webhooks") from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Invalid webhook") from exc

    try:
        result = handle_stripe_event(db, event)
        db.commit()
        return {"received": True, **result}
    except Exception:
        db.commit()
        raise


@router.post("/admin/customers/{customer_id}/invoice-draft")
def admin_create_invoice_draft(
    customer_id: str,
    db: Session = Depends(get_db),
    _: None = Depends(require_admin),
    period_key: str | None = None,
):
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    invoice = create_invoice_draft(db, customer, period_key=period_key or current_period_key())
    db.commit()
    return {
        "invoice_id": invoice.id,
        "period_key": invoice.period_key,
        "amount_cents": invoice.amount_cents,
        "status": invoice.status,
        "stripe_invoice_id": invoice.stripe_invoice_id,
    }


@router.get("/admin/disputes")
def list_disputes(db: Session = Depends(get_db), _: None = Depends(require_admin)):
    rows = db.scalars(select(BillingDispute).order_by(BillingDispute.created_at.desc()).limit(100)).all()
    return [
        {
            "stripe_dispute_id": d.stripe_dispute_id,
            "customer_id": d.customer_id,
            "amount_cents": d.amount_cents,
            "status": d.status,
            "reason": d.reason,
            "created_at": d.created_at.isoformat(),
        }
        for d in rows
    ]