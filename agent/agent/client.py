from typing import Any

import httpx

from agent.config import settings


class ServerClient:
    """HTTP client with connection pooling for agent ↔ server traffic."""

    def __init__(self, agent_token: str):
        self._token = agent_token
        limits = httpx.Limits(
            max_connections=settings.http_max_connections,
            max_keepalive_connections=settings.http_keepalive_connections,
        )
        headers = {}
        if agent_token and agent_token != "unused":
            headers["Authorization"] = f"Bearer {agent_token}"
        self._http = httpx.Client(
            base_url=settings.server_url.rstrip("/"),
            headers=headers,
            timeout=httpx.Timeout(60.0, connect=10.0),
            limits=limits,
        )

    @property
    def headers(self) -> dict[str, str]:
        return dict(self._http.headers)

    @property
    def http(self) -> httpx.Client:
        return self._http

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> "ServerClient":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def register(self, email: str, password: str, fingerprint: str, platform: str) -> dict:
        payload = {
            "email": email,
            "password": password,
            "device_fingerprint": fingerprint,
            "platform": platform,
            "terms_accepted": True,
        }
        r = self._http.post("/api/v1/agents/register", json=payload)
        r.raise_for_status()
        return r.json()

    def set_allocation(self, allocated_gb: float) -> dict:
        r = self._http.patch("/api/v1/agents/me/storage", json={"allocated_gb": allocated_gb})
        r.raise_for_status()
        return r.json()

    def heartbeat(self, telemetry: dict) -> dict:
        r = self._http.post("/api/v1/agents/me/heartbeat", json=telemetry)
        r.raise_for_status()
        return r.json()

    def wallet(self) -> dict:
        r = self._http.get("/api/v1/agents/me/wallet")
        r.raise_for_status()
        return r.json()

    def decommission(self) -> dict:
        r = self._http.post("/api/v1/agents/me/decommission")
        r.raise_for_status()
        return r.json()

    def rotate_token(self) -> dict:
        r = self._http.post("/api/v1/agents/me/rotate-token")
        r.raise_for_status()
        data = r.json()
        token = data.get("agent_token")
        if token:
            self._token = token
            self._http.headers["Authorization"] = f"Bearer {token}"
        return data

    def me(self) -> dict:
        r = self._http.get("/api/v1/agents/me")
        r.raise_for_status()
        return r.json()