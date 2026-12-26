from app.services.crypto import decrypt_object_payload, encrypt_blob


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_register_agent(client):
    r = client.post(
        "/api/v1/agents/register",
        json={
            "email": "host@example.com",
            "password": "secret12",
            "device_fingerprint": "fp1",
            "platform": "linux",
            "terms_accepted": True,
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert "agent_token" in body


def test_admin_requires_key(client):
    r = client.get("/api/v1/admin/metrics")
    assert r.status_code == 401


def test_admin_metrics(client, admin_headers):
    r = client.get("/api/v1/admin/metrics", headers=admin_headers)
    assert r.status_code == 200
    assert "supply" in r.json()


def test_customer_bootstrap_and_sla(client):
    boot = client.post("/api/v1/storage/customers/bootstrap?name=Acme")
    assert boot.status_code == 200
    api_key = boot.json()["api_key"]
    sla = client.get(
        "/api/v1/storage/customers/me/sla-dashboard",
        headers={"X-Api-Key": api_key},
    )
    assert sla.status_code == 200
    assert sla.json()["object_count"] == 0


def test_per_object_dek_roundtrip():
    plain = b"hello crowdstorage"
    ciphertext, wrapped = encrypt_blob(plain)
    out = decrypt_object_payload(ciphertext, wrapped)
    assert out == plain


def test_legacy_decrypt_without_wrapped_dek():
    from app.services.crypto import encrypt_with_dek, _master_key

    plain = b"legacy"
    ciphertext = encrypt_with_dek(plain, _master_key())
    assert decrypt_object_payload(ciphertext, None) == plain


def test_rebuild_scan(client, admin_headers):
    r = client.post("/api/v1/admin/rebuild/scan", headers=admin_headers)
    assert r.status_code == 200