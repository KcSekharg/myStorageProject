from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import StorageBucket, StorageObject, UsageRecord
from app.services.pricing import customer_storage_charge


def record_put(db: Session, *, customer_id: str, bucket: StorageBucket, size_bytes: int) -> None:
    logical = db.scalar(
        select(func.coalesce(func.sum(StorageObject.size_bytes), 0))
        .join(StorageBucket, StorageBucket.id == StorageObject.bucket_id)
        .where(StorageBucket.customer_id == customer_id)
    )
    db.add(
        UsageRecord(
            customer_id=customer_id,
            bucket_id=bucket.id,
            logical_bytes_stored=int(logical or 0) + size_bytes,
            api_puts=1,
        )
    )


def record_get(
    db: Session,
    *,
    customer_id: str,
    bucket_id: str,
    egress_bytes: int,
    relay_bytes: int = 0,
) -> None:
    db.add(
        UsageRecord(
            customer_id=customer_id,
            bucket_id=bucket_id,
            egress_bytes=egress_bytes,
            relay_bytes=relay_bytes,
            api_gets=1,
        )
    )


def estimate_monthly_invoice_cents(db: Session, customer_id: str, tier: str = "edge_standard") -> dict:
    logical_bytes = db.scalar(
        select(func.coalesce(func.sum(StorageObject.size_bytes), 0))
        .join(StorageBucket, StorageBucket.id == StorageObject.bucket_id)
        .where(StorageBucket.customer_id == customer_id)
    )
    logical_gb = (logical_bytes or 0) / (1024**3)
    storage_usd = customer_storage_charge(logical_gb, tier)
    egress_bytes = db.scalar(
        select(func.coalesce(func.sum(UsageRecord.egress_bytes), 0)).where(UsageRecord.customer_id == customer_id)
    )
    egress_gb = (egress_bytes or 0) / (1024**3)
    relay_bytes = db.scalar(
        select(func.coalesce(func.sum(UsageRecord.relay_bytes), 0)).where(UsageRecord.customer_id == customer_id)
    )
    relay_gb = (relay_bytes or 0) / (1024**3)
    from app.config import settings
    from app.services.pricing import CUSTOMER_TIERS

    rates = CUSTOMER_TIERS.get(tier, CUSTOMER_TIERS["edge_standard"])
    egress_usd = egress_gb * rates["egress_per_gb"]
    relay_usd = relay_gb * settings.relay_egress_price_per_gb_usd
    total_usd = storage_usd + egress_usd + relay_usd
    return {
        "logical_gb": round(logical_gb, 4),
        "egress_gb": round(egress_gb, 4),
        "relay_gb": round(relay_gb, 4),
        "estimated_usd": round(total_usd, 2),
        "storage_usd": round(storage_usd, 2),
        "egress_usd": round(egress_usd, 2),
        "relay_usd": round(relay_usd, 2),
    }