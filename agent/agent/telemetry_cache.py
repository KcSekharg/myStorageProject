import json
import time
from typing import Any

from agent.config import settings

CACHE_FILE = settings.state_dir / "telemetry_cache.json"


def _load() -> dict[str, Any]:
    if not CACHE_FILE.exists():
        return {}
    return json.loads(CACHE_FILE.read_text(encoding="utf-8"))


def _save(data: dict[str, Any]) -> None:
    CACHE_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def get_fresh(key: str, max_age_seconds: int) -> Any | None:
    data = _load()
    entry = data.get(key)
    if not entry:
        return None
    if time.time() - entry.get("ts", 0) > max_age_seconds:
        return None
    return entry.get("value")


def put(key: str, value: Any) -> None:
    data = _load()
    data[key] = {"ts": time.time(), "value": value}
    _save(data)