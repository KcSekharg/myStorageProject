from datetime import datetime
from io import BytesIO

from app.config import settings
from app.models import Agent, Wallet
from app.services.revenue_pool import run_revenue_linked_settlement
from sqlalchemy import select


def test_revenue_linked_settlement(client, db, qualify_hosts):
    qualify_hosts()
    boot = client.post("/api/v1/storage/customers/bootstrap?name=PayCo")
    api_key = boot.json()["api_key"]
    headers = {"X-Api-Key": api_key}
    client.post("/api/v1/storage/buckets", headers=headers, json={"name": "data", "tier": "edge_standard"})
    client.put(
        "/api/v1/storage/buckets/data/objects/a.bin",
        headers=headers,
        files={"file": ("a.bin", BytesIO(b"x" * 1024), "application/octet-stream")},
    )

    agents = db.scalars(select(Agent).where(Agent.qualified_at.is_not(None))).all()
    assert len(agents) >= 1

    result = run_revenue_linked_settlement(db)
    db.commit()

    assert result.get("skipped") is not True
    assert result["gross_revenue_cents"] >= 0
    assert result["provider_pool_cents"] >= 0
    total_vested = sum((db.get(Wallet, a.id) or Wallet(agent_id=a.id)).vested_cents for a in agents)
    assert result["distributed_cents"] == total_vested or result["distributed_cents"] == 0

    again = run_revenue_linked_settlement(db)
    assert again.get("skipped") is True