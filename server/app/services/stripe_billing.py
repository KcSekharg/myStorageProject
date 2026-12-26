"""Stripe Billing / Connect integration (live when STRIPE_* env configured)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import BillingDispute, Customer, CustomerInvoice, StripeWebhookEvent
from app.services.metering import estimate_monthly_invoice_cents


def stripe_live() -> bool:
    return bool(settings.stripe_api_key and settings.stripe_webhook_secret)


def _stripe_client():
    import stripe  # type: ignore

    stripe.api_key = settings.stripe_api_key
    return stripe


def ensure_stripe_customer(db: Session, customer: Customer) -> str | None:
    if not settings.stripe_api_key:
        return None
    if customer.stripe_customer_id:
        return customer.stripe_customer_id
    stripe = _stripe_client()
    payload: dict = {"name": customer.company_name or customer.name, "metadata": {"crowdstorage_customer_id": customer.id}}
    if customer.contact_email:
        payload["email"] = customer.contact_email
    created = stripe.Customer.create(**payload)
    customer.stripe_customer_id = created["id"]
    db.flush()
    return customer.stripe_customer_id


def current_period_key() -> str:
    now = datetime.utcnow()
    return f"{now.year}-{now.month:02d}"


def create_invoice_draft(db: Session, customer: Customer, *, period_key: str | None = None) -> CustomerInvoice:
    period_key = period_key or current_period_key()
    existing = db.scalar(
        select(CustomerInvoice).where(
            CustomerInvoice.customer_id == customer.id,
            CustomerInvoice.period_key == period_key,
        )
    )
    if existing:
        return existing

    estimate = estimate_monthly_invoice_cents(db, customer.id)
    amount_cents = int(round(estimate["estimated_usd"] * 100))
    invoice = CustomerInvoice(
        customer_id=customer.id,
        period_key=period_key,
        amount_cents=amount_cents,
        status="draft",
    )
    db.add(invoice)
    db.flush()

    if settings.stripe_api_key:
        ensure_stripe_customer(db, customer)
        stripe = _stripe_client()
        stripe_invoice = stripe.Invoice.create(
            customer=customer.stripe_customer_id,
            collection_method="send_invoice",
            days_until_due=14,
            metadata={
                "crowdstorage_customer_id": customer.id,
                "period_key": period_key,
                "internal_invoice_id": invoice.id,
            },
        )
        stripe.InvoiceItem.create(
            customer=customer.stripe_customer_id,
            invoice=stripe_invoice["id"],
            amount=amount_cents,
            currency="usd",
            description=f"CrowdStorage usage {period_key}",
        )
        finalized = stripe.Invoice.finalize_invoice(stripe_invoice["id"])
        invoice.stripe_invoice_id = finalized["id"]
        invoice.status = "open"
    db.flush()
    return invoice


def record_webhook_event(db: Session, event_id: str, event_type: str) -> StripeWebhookEvent | None:
    existing = db.scalar(select(StripeWebhookEvent).where(StripeWebhookEvent.stripe_event_id == event_id))
    if existing:
        return None
    row = StripeWebhookEvent(stripe_event_id=event_id, event_type=event_type, status="processing")
    db.add(row)
    db.flush()
    return row


def handle_stripe_event(db: Session, event: dict) -> dict:
    event_id = event.get("id", "")
    event_type = event.get("type", "")
    row = record_webhook_event(db, event_id, event_type)
    if row is None:
        return {"duplicate": True, "type": event_type}

    try:
        result = _dispatch_stripe_event(db, event)
        row.status = "processed"
        db.flush()
        return result
    except Exception as exc:
        row.status = "failed"
        row.error_message = str(exc)[:500]
        db.flush()
        raise


def _dispatch_stripe_event(db: Session, event: dict) -> dict:
    event_type = event.get("type", "")
    data = event.get("data", {}).get("object", {})

    if event_type == "invoice.paid":
        return _on_invoice_paid(db, data)
    if event_type == "invoice.payment_failed":
        return _on_invoice_failed(db, data)
    if event_type == "customer.subscription.deleted":
        return _on_subscription_deleted(db, data)
    if event_type == "charge.dispute.created":
        return _on_dispute_created(db, data)
    if event_type in ("invoice.created", "checkout.session.completed", "customer.subscription.updated"):
        return {"handled": True, "type": event_type, "detail": "acknowledged"}
    return {"handled": False, "type": event_type}


def _customer_from_stripe(db: Session, data: dict) -> Customer | None:
    stripe_customer_id = data.get("customer")
    if not stripe_customer_id:
        meta = data.get("metadata") or {}
        internal_id = meta.get("crowdstorage_customer_id")
        if internal_id:
            return db.get(Customer, internal_id)
        return None
    return db.scalar(select(Customer).where(Customer.stripe_customer_id == stripe_customer_id))


def _on_invoice_paid(db: Session, data: dict) -> dict:
    customer = _customer_from_stripe(db, data)
    stripe_invoice_id = data.get("id")
    internal = db.scalar(select(CustomerInvoice).where(CustomerInvoice.stripe_invoice_id == stripe_invoice_id))
    if internal:
        internal.status = "paid"
        internal.paid_at = datetime.utcnow()
    if customer:
        customer.billing_status = "active"
    return {"invoice_paid": stripe_invoice_id}


def _on_invoice_failed(db: Session, data: dict) -> dict:
    customer = _customer_from_stripe(db, data)
    stripe_invoice_id = data.get("id")
    internal = db.scalar(select(CustomerInvoice).where(CustomerInvoice.stripe_invoice_id == stripe_invoice_id))
    if internal:
        internal.status = "past_due"
    if customer:
        customer.billing_status = "past_due"
    return {"invoice_failed": stripe_invoice_id}


def _on_subscription_deleted(db: Session, data: dict) -> dict:
    customer = _customer_from_stripe(db, data)
    if customer:
        customer.billing_status = "canceled"
    return {"subscription_deleted": True}


def _on_dispute_created(db: Session, data: dict) -> dict:
    dispute_id = data.get("id", "")
    existing = db.scalar(select(BillingDispute).where(BillingDispute.stripe_dispute_id == dispute_id))
    if existing:
        return {"dispute_duplicate": dispute_id}
    customer = _customer_from_stripe(db, data)
    dispute = BillingDispute(
        stripe_dispute_id=dispute_id,
        customer_id=customer.id if customer else None,
        amount_cents=int(data.get("amount", 0)),
        currency=(data.get("currency") or "usd").upper(),
        status=data.get("status", "needs_response"),
        reason=data.get("reason"),
    )
    db.add(dispute)
    if customer:
        customer.billing_status = "disputed"
    return {"dispute_created": dispute_id}


def create_connect_onboarding_link(db: Session, agent_id: str, email: str) -> dict:
    if not settings.stripe_api_key:
        return {
            "mode": "stub",
            "url": f"{settings.app_public_url}/app/host?connect=stub",
            "message": "Configure STRIPE_API_KEY for live Connect onboarding.",
        }
    from app.models import Agent

    agent = db.get(Agent, agent_id)
    if agent is None:
        raise ValueError("agent not found")
    stripe = _stripe_client()
    if not agent.stripe_connect_account_id:
        account = stripe.Account.create(type="express", email=email, metadata={"agent_id": agent_id})
        agent.stripe_connect_account_id = account["id"]
        agent.payout_account_status = "pending"
        db.flush()
    link = stripe.AccountLink.create(
        account=agent.stripe_connect_account_id,
        refresh_url=settings.stripe_connect_refresh_url,
        return_url=settings.stripe_connect_return_url,
        type="account_onboarding",
    )
    return {"mode": "live", "url": link["url"]}