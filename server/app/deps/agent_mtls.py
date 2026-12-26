from fastapi import HTTPException, Request, status

from app.config import settings
from app.models import Agent


def verify_agent_client_cert(request: Request, agent: Agent) -> None:
    if not settings.agent_mtls_required and not agent.client_cert_sha256:
        return
    header = settings.agent_mtls_header
    presented = request.headers.get(header) or getattr(request.state, "client_cert_sha256", None)
    if not presented:
        if settings.agent_mtls_required:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Missing {header} (configure API gateway mTLS)",
            )
        return
    expected = (agent.client_cert_sha256 or "").lower()
    if expected and presented.lower() != expected:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Client certificate mismatch")
    if settings.agent_mtls_required and not expected:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Agent has no registered client certificate fingerprint",
        )