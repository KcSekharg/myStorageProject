import os
import uuid
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

os.environ.setdefault("APP_ENV", "development")
os.environ.setdefault("ADMIN_API_KEY", "test-admin")
os.environ.setdefault("REBUILD_WORKER_ENABLED", "false")
os.environ.setdefault("DATABASE_URL", f"sqlite:///{Path(__file__).resolve().parent / 'test.db'}")

from app.database import Base, SessionLocal, engine
from app.main import app
from app.migrations import run_sqlite_patches

Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)
run_sqlite_patches(engine)


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def admin_headers() -> dict[str, str]:
    return {"X-Admin-Key": "test-admin"}


@pytest.fixture
def db() -> Session:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def qualify_hosts(client: TestClient, db: Session):
    """Register and qualify three distinct-region hosts for placement tests."""

    def _run() -> list[str]:
        from sqlalchemy import select

        from app.models import Agent

        tokens: list[str] = []
        tag = uuid.uuid4().hex[:8]
        for i in range(3):
            email = f"host{i}-{tag}@example.com"
            r = client.post(
                "/api/v1/agents/register",
                json={
                    "email": email,
                    "password": "secret1234",
                    "device_fingerprint": f"fp-{i}",
                    "platform": "linux",
                    "terms_accepted": True,
                },
            )
            assert r.status_code == 200
            tokens.append(r.json()["agent_token"])
            agent = db.scalar(select(Agent).where(Agent.email == email))
            assert agent
            agent.qualified_at = datetime.utcnow()
            agent.allocated_gb = 100.0
            agent.region = f"region-{i}"
        db.commit()
        return tokens

    return _run