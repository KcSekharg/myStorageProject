import asyncio
import logging
from datetime import datetime, timezone

from agent.chunk_store import ChunkStore
from agent.client import ServerClient
from agent.config import settings
from agent.state import load_credentials, load_pending_challenges, load_permissions, save_credentials, save_pending_challenges
from agent.telemetry import collect_telemetry

logger = logging.getLogger(__name__)


def _tick(client: ServerClient, store: ChunkStore) -> None:
    permissions = load_permissions()
    pending = load_pending_challenges()
    telemetry = collect_telemetry(permissions, client.http)
    telemetry["proof_responses"] = store.answer_challenges(pending)
    resp = client.heartbeat(telemetry)
    applied = store.sync_assignments(resp.get("assignments", []), client.http)
    save_pending_challenges(resp.get("challenges", []))
    for w in resp.get("warnings") or []:
        logger.warning("server warning: %s", w)
    logger.info(
        "heartbeat ok status=%s tier=%s score=%s accrual=%s chunks=%s proofs_ok=%s",
        resp.get("agent_status"),
        resp.get("trust_tier"),
        resp.get("score_snapshot"),
        resp.get("accrual_cents_this_tick"),
        applied,
        resp.get("proofs_verified"),
    )


def _maybe_rotate_token(client: ServerClient) -> None:
    try:
        me = client.me()
        exp = me.get("token_expires_at") or me.get("expires_at")
        if not exp:
            return
        expires = datetime.fromisoformat(exp.replace("Z", "+00:00"))
        now = datetime.now(timezone.utc)
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        days_left = (expires - now).total_seconds() / 86400
        if days_left <= 7:
            rot = client.rotate_token()
            creds = load_credentials()
            save_credentials(creds["agent_id"], rot["agent_token"], creds["email"])
            logger.info("rotated agent token (%.1f days to expiry)", days_left)
    except Exception:
        logger.exception("token rotation check failed")


async def run_loop() -> None:
    creds = load_credentials()
    store = ChunkStore()
    with ServerClient(creds["agent_token"]) as client:
        while True:
            try:
                await asyncio.to_thread(_maybe_rotate_token, client)
                await asyncio.to_thread(_tick, client, store)
            except Exception:
                logger.exception("heartbeat failed")
            await asyncio.sleep(settings.heartbeat_interval_seconds)