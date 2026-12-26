import asyncio
import logging

from app.config import settings
from app.database import SessionLocal
from app.services.rebuild import process_rebuild_queue, scan_under_replicated_chunks

logger = logging.getLogger(__name__)


async def run_rebuild_worker(stop: asyncio.Event) -> None:
    interval = max(30, settings.rebuild_worker_interval_seconds)
    while not stop.is_set():
        try:
            db = SessionLocal()
            try:
                enqueued = scan_under_replicated_chunks(db)
                result = process_rebuild_queue(db, limit=settings.rebuild_worker_batch_size)
                db.commit()
                if enqueued or result.get("processed"):
                    logger.info("rebuild_worker enqueued=%s result=%s", enqueued, result)
            finally:
                db.close()
        except Exception:
            logger.exception("rebuild_worker tick failed")
        try:
            await asyncio.wait_for(stop.wait(), timeout=interval)
        except asyncio.TimeoutError:
            continue