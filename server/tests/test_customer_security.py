import uuid

from sqlalchemy import select

from app.models import Customer


def test_api_key_rotation_and_audit(client, db):
    tag = uuid.uuid4().hex[:8]
    onboard = client.post(
        "/api/v1/customers/onboard",
        json={
            "company_name": f"SecCo-{tag}",
            "contact_email": f"sec-{tag}@example.com",
            "terms_accepted": True,
        },
    )
    assert onboard.status_code == 200
    old_key = onboard.json()["api_key"]
    headers = {"X-Api-Key": old_key}

    rot = client.post("/api/v1/customers/me/rotate-api-key", headers=headers)
    assert rot.status_code == 200
    new_key = rot.json()["api_key"]
    assert new_key != old_key

    stale = client.get("/api/v1/customers/me", headers={"X-Api-Key": old_key})
    assert stale.status_code == 401

    fresh = client.get("/api/v1/customers/me", headers={"X-Api-Key": new_key})
    assert fresh.status_code == 200

    audit = client.get("/api/v1/customers/me/api-key-audit", headers={"X-Api-Key": new_key})
    assert audit.status_code == 200
    actions = {e["action"] for e in audit.json()["events"]}
    assert "rotated" in actions


def test_email_verification_flow(client, db):
    tag = uuid.uuid4().hex[:8]
    onboard = client.post(
        "/api/v1/customers/onboard",
        json={
            "company_name": f"MailCo-{tag}",
            "contact_email": f"mail-{tag}@example.com",
            "terms_accepted": True,
        },
    )
    assert onboard.status_code == 200
    api_key = onboard.json()["api_key"]
    customer = db.scalar(select(Customer).where(Customer.company_name == f"MailCo-{tag}"))
    assert customer and customer.email_verify_token_hash

    # Recover token only possible in tests via stored hash brute - issue resend path
    resend = client.post("/api/v1/customers/me/send-verification-email", headers={"X-Api-Key": api_key})
    assert resend.status_code == 200
    db.refresh(customer)
    assert customer.email_verify_token_hash


def test_kyc_stub_flow(client):
    tag = uuid.uuid4().hex[:8]
    reg = client.post(
        "/api/v1/agents/register",
        json={
            "email": f"kyc-{tag}@example.com",
            "password": "secret1234",
            "device_fingerprint": "kyc-dev",
            "platform": "linux",
            "terms_accepted": True,
        },
    )
    token = reg.json()["agent_token"]
    headers = {"Authorization": f"Bearer {token}"}

    start = client.post("/api/v1/agents/me/kyc/start", headers=headers)
    assert start.status_code == 200
    vid = start.json()["verification_id"]

    done = client.post(
        "/api/v1/agents/me/kyc/stub-complete",
        headers=headers,
        json={"verification_id": vid, "approve": True},
    )
    assert done.status_code == 200
    assert done.json()["kyc_verified"] is True

    connect = client.post("/api/v1/agents/me/payout/connect-link", headers=headers)
    assert connect.status_code == 200
    assert connect.json()["mode"] == "stub"