from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import StorageObject
from app.services import kms


def rewrap_object_deks(db: Session, *, limit: int = 200) -> dict:
    """Re-wrap DEKs after KMS key rotation (control plane holds plaintext DEK briefly)."""
    rows = db.scalars(select(StorageObject).where(StorageObject.wrapped_dek.is_not(None)).limit(limit)).all()
    updated = 0
    for obj in rows:
        if not obj.wrapped_dek:
            continue
        dek = kms.unwrap_dek(obj.wrapped_dek)
        obj.wrapped_dek = kms.wrap_dek(dek)
        updated += 1
    return {"processed": len(rows), "rewrapped": updated}