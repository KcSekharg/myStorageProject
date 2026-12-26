from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ContentBlocklist


def is_blocked(db: Session, content_sha256: str) -> bool:
    row = db.scalar(select(ContentBlocklist).where(ContentBlocklist.content_sha256 == content_sha256))
    return row is not None


def block_hash(db: Session, content_sha256: str, reason: str) -> None:
    if is_blocked(db, content_sha256):
        return
    db.add(ContentBlocklist(content_sha256=content_sha256, reason=reason))