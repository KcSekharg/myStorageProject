from datetime import datetime
from io import BytesIO

from sqlalchemy import select

from app.models import AssignmentStatus, ChunkAssignment, ObjectChunk, StorageObject


def _activate_replicas(db, object_id: str) -> None:
    chunk_ids = [
        c.id for c in db.scalars(select(ObjectChunk).where(ObjectChunk.object_id == object_id)).all()
    ]
    for a in db.scalars(select(ChunkAssignment).where(ChunkAssignment.chunk_id.in_(chunk_ids))).all():
        a.status = AssignmentStatus.active
        a.activated_at = datetime.utcnow()
    db.commit()


def test_put_object_e2e(client, qualify_hosts, db):
    qualify_hosts()
    boot = client.post("/api/v1/storage/customers/bootstrap?name=IngestCo")
    api_key = boot.json()["api_key"]
    headers = {"X-Api-Key": api_key}
    client.post("/api/v1/storage/buckets", headers=headers, json={"name": "backup", "tier": "edge_standard"})
    payload = b"e2e payload for crowdstorage"
    r = client.put(
        "/api/v1/storage/buckets/backup/objects/demo.txt",
        headers=headers,
        files={"file": ("demo.txt", BytesIO(payload), "text/plain")},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["size_bytes"] == len(payload)
    assert body["placements_created"] >= 1
    _activate_replicas(db, body["object_id"])

    get_r = client.get("/api/v1/storage/buckets/backup/objects/demo.txt", headers=headers)
    assert get_r.status_code == 200
    assert get_r.content == payload

    sla = client.get("/api/v1/storage/customers/me/sla-dashboard", headers=headers)
    assert sla.json()["object_count"] == 1