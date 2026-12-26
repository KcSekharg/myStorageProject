import json
from pathlib import Path

from agent.config import settings


STATE_FILE = settings.state_dir / "credentials.json"
PERMISSIONS_FILE = settings.state_dir / "permissions.json"
CHALLENGE_CACHE_FILE = settings.state_dir / "challenges.json"


def save_credentials(agent_id: str, agent_token: str, email: str) -> None:
    STATE_FILE.write_text(
        json.dumps({"agent_id": agent_id, "agent_token": agent_token, "email": email}, indent=2),
        encoding="utf-8",
    )


def load_credentials() -> dict:
    if not STATE_FILE.exists():
        raise FileNotFoundError(f"No credentials at {STATE_FILE}; run onboard first.")
    return json.loads(STATE_FILE.read_text(encoding="utf-8"))


def save_permissions(permissions: dict[str, bool]) -> None:
    PERMISSIONS_FILE.write_text(json.dumps(permissions, indent=2), encoding="utf-8")


def load_permissions() -> dict[str, bool]:
    if not PERMISSIONS_FILE.exists():
        return {
            "storage": True,
            "network_metrics": True,
            "location_region": True,
            "background_sync": True,
        }
    return json.loads(PERMISSIONS_FILE.read_text(encoding="utf-8"))


def load_pending_challenges() -> list[dict]:
    if not CHALLENGE_CACHE_FILE.exists():
        return []
    return json.loads(CHALLENGE_CACHE_FILE.read_text(encoding="utf-8"))


def save_pending_challenges(challenges: list[dict]) -> None:
    CHALLENGE_CACHE_FILE.write_text(json.dumps(challenges, indent=2), encoding="utf-8")