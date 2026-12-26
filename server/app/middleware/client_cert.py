import hashlib

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.config import settings


def _fingerprint_pem(pem: bytes) -> str:
    return hashlib.sha256(pem).hexdigest()


class ClientCertMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path.startswith("/api/v1/agents"):
            header = request.headers.get(settings.agent_mtls_header)
            if not header:
                tls = request.scope.get("extensions", {}).get("tls") or {}
                cert = tls.get("client_cert") or tls.get("client")
                if isinstance(cert, (bytes, bytearray)):
                    request.state.client_cert_sha256 = _fingerprint_pem(cert)
                elif cert:
                    request.state.client_cert_sha256 = str(cert).lower()
        return await call_next(request)