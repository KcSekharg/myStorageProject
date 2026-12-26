import uuid


def test_customer_onboard_and_fleet_token(client):
    tag = uuid.uuid4().hex[:8]
    email = f"fleet-ops-{tag}@acme-example.com"
    r = client.post(
        "/api/v1/customers/onboard",
        json={
            "company_name": "Acme IoT",
            "contact_email": email,
            "terms_accepted": True,
            "initial_bucket": "iot-data",
        },
    )
    assert r.status_code == 200
    api_key = r.json()["api_key"]
    headers = {"X-Api-Key": api_key}

    reg = client.post(
        "/api/v1/agents/register",
        json={
            "email": f"edge-gw-{tag}@acme-example.com",
            "password": "secret1234",
            "device_fingerprint": "gw-1",
            "platform": "linux",
            "terms_accepted": True,
        },
    )
    assert reg.status_code == 200
    agent_token = reg.json()["agent_token"]

    tok = client.post(
        "/api/v1/customers/me/fleet/enrollment-tokens",
        headers=headers,
        json={"label": "line-1", "device_type": "iot_gateway"},
    )
    assert tok.status_code == 200
    enrollment = tok.json()["enrollment_token"]

    enroll = client.post(
        "/api/v1/agents/me/fleet/enroll",
        headers={"Authorization": f"Bearer {agent_token}"},
        json={"enrollment_token": enrollment, "device_label": "factory-gw-1"},
    )
    assert enroll.status_code == 200

    fleet = client.get("/api/v1/customers/me/fleet/devices", headers=headers)
    assert len(fleet.json()) == 1
    device_id = fleet.json()[0]["device_id"]

    other_customer = client.post(
        "/api/v1/customers/onboard",
        json={
            "company_name": "Other IoT",
            "contact_email": f"other-{tag}@acme-example.com",
            "terms_accepted": True,
        },
    )
    other_headers = {"X-Api-Key": other_customer.json()["api_key"]}
    not_owned = client.delete(
        f"/api/v1/customers/me/fleet/devices/{device_id}",
        headers=other_headers,
    )
    assert not_owned.status_code == 404

    removed = client.delete(
        f"/api/v1/customers/me/fleet/devices/{device_id}",
        headers=headers,
    )
    assert removed.status_code == 200
    assert removed.json()["ok"] is True
    assert client.get("/api/v1/customers/me/fleet/devices", headers=headers).json() == []
    profile = client.get(
        "/api/v1/agents/me",
        headers={"Authorization": f"Bearer {agent_token}"},
    )
    assert profile.status_code == 200
    assert profile.json()["status"] == "active"


def test_terms_acceptance_is_audited(client, db, admin_headers):
    from app.models import TermsAcceptanceAudit

    r = client.post(
        "/api/v1/customers/onboard",
        headers={"User-Agent": "audit-test-client"},
        json={
            "company_name": "Audit Test Co",
            "contact_email": f"audit-{uuid.uuid4().hex}@example.com",
            "terms_accepted": True,
        },
    )
    assert r.status_code == 200

    rows = db.query(TermsAcceptanceAudit).all()
    assert len(rows) >= 1
    audit = next(row for row in rows if row.subject_id == r.json()["customer_id"])
    assert audit.document_type == "customer_agreement"
    assert audit.document_version == "customer-v1"
    assert audit.user_agent == "audit-test-client"

    admin = client.get("/api/v1/admin/terms-acceptance", headers=admin_headers)
    assert admin.status_code == 200
    assert any(row["subject_id"] == r.json()["customer_id"] for row in admin.json())