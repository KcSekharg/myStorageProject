import uuid

from app.services.stripe_billing import create_invoice_draft, current_period_key, handle_stripe_event


def test_billing_status_stub(client, admin_headers):
    r = client.get("/api/v1/billing/status", headers=admin_headers)
    assert r.status_code == 200
    data = r.json()
    assert data["mode"] == "stub"


def test_stripe_webhook_requires_secret(client):
    r = client.post("/api/v1/billing/stripe/webhook", content=b"{}")
    assert r.status_code == 503


def test_invoice_draft_and_webhook_idempotent(client, db, admin_headers):
    tag = uuid.uuid4().hex[:8]
    onboard = client.post(
        "/api/v1/customers/onboard",
        json={
            "company_name": f"BillCo-{tag}",
            "contact_email": f"bill-{tag}@example.com",
            "terms_accepted": True,
        },
    )
    assert onboard.status_code == 200
    customer_id = onboard.json()["customer_id"]

    draft = client.post(f"/api/v1/billing/admin/customers/{customer_id}/invoice-draft", headers=admin_headers)
    assert draft.status_code == 200
    body = draft.json()
    assert body["amount_cents"] >= 0
    assert body["period_key"] == current_period_key()

    dup = client.post(f"/api/v1/billing/admin/customers/{customer_id}/invoice-draft", headers=admin_headers)
    assert dup.status_code == 200
    assert dup.json()["invoice_id"] == body["invoice_id"]

    event = {
        "id": f"evt_test_{tag}",
        "type": "invoice.paid",
        "data": {
            "object": {
                "id": body.get("stripe_invoice_id") or f"in_test_{tag}",
                "customer": None,
                "metadata": {"crowdstorage_customer_id": customer_id},
            }
        },
    }
    first = handle_stripe_event(db, event)
    db.commit()
    assert first.get("duplicate") is not True

    second = handle_stripe_event(db, event)
    db.commit()
    assert second.get("duplicate") is True


def test_dispute_webhook_creates_record(client, db):
    tag = uuid.uuid4().hex[:8]
    event = {
        "id": f"evt_disp_{tag}",
        "type": "charge.dispute.created",
        "data": {
            "object": {
                "id": f"dp_{tag}",
                "amount": 5000,
                "currency": "usd",
                "status": "needs_response",
                "reason": "fraudulent",
                "customer": None,
            }
        },
    }
    result = handle_stripe_event(db, event)
    db.commit()
    assert result.get("dispute_created")

    admin = client.get("/api/v1/billing/admin/disputes", headers={"X-Admin-Key": "test-admin"})
    assert admin.status_code == 200
    assert any(d["stripe_dispute_id"] == f"dp_{tag}" for d in admin.json())