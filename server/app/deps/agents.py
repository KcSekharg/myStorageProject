from datetime import datetime

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps.agent_mtls import verify_agent_client_cert
from app.models import Agent, AgentStatus
from app.security import hash_token


def get_current_agent(
    request: Request,
    authorization: str | None = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_db),
) -> Agent:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token")
    token = authorization.removeprefix("Bearer ").strip()
    agent = db.scalar(select(Agent).where(Agent.token_hash == hash_token(token)))
    if agent is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid agent token")
    if agent.status == AgentStatus.decommissioned:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Agent decommissioned")
    if agent.token_expires_at and agent.token_expires_at < datetime.utcnow():
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Agent token expired; rotate token")
    verify_agent_client_cert(request, agent)
    return agent