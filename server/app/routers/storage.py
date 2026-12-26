import hashlib
import secrets

from fastapi import APIRouter, Depends, File, Header, HTTPException, UploadFile, status
from fastapi.responses import Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.deps.customers import get_customer
from app.models import Customer, RebuildTask, RebuildTaskStatus, StorageBucket, StorageObject
from app.schemas import BucketCreate, ObjectPutResponse
from app.security import hash_token
from app.services.chunks import ingest_object, placement_count, reconstruct_object
from app.services.content_policy import is_blocked
from app.services.crypto import decrypt_object_payload
from app.services.metering import estimate_monthly_invoice_cents, record_get, record_put
from app.services.placement import count_active_replicas, placement_note_for_object

router = APIRouter(prefix="/api/v1/storage", tags=["storage"])


@router.post("/customers/bootstrap")
def bootstrap_customer(name: str, db: Session = Depends(get_db)):
    if not settings.customer_bootstrap_enabled:
        raise HTTPException(status_code=404, detail="Not found")
    api_key = secrets.token_urlsafe(24)
    customer = Customer(name=name, api_key_hash=hash_token(api_key))
    db.add(customer)
    db.commit()
    db.refresh(customer)
    return {"customer_id": customer.id, "api_key": api_key, "note": "Store API key securely"}


@router.get("/customers/me/sla-dashboard")
def sla_dashboard(customer: Customer = Depends(get_customer), db: Session = Depends(get_db)):
    objects = db.scalars(
        select(StorageObject)
        .join(StorageBucket, StorageBucket.id == StorageObject.bucket_id)
        .where(StorageBucket.customer_id == customer.id)
    ).all()
    rows = []
    from app.models import ObjectChunk

    for obj in objects:
        active = count_active_replicas(db, obj)
        healthy = active >= max(1, obj.replica_count // 2)
        chunk_ids = [
            c.id
            for c in db.scalars(select(ObjectChunk).where(ObjectChunk.object_id == obj.id)).all()
        ]
        pending_rebuilds = 0
        if chunk_ids:
            pending_rebuilds = db.scalar(
                select(func.count())
                .select_from(RebuildTask)
                .where(
                    RebuildTask.chunk_id.in_(chunk_ids),
                    RebuildTask.status == RebuildTaskStatus.pending,
                )
            ) or 0
        rows.append(
            {
                "object_id": obj.id,
                "key": obj.object_key,
                "size_bytes": obj.size_bytes,
                "replica_target": obj.replica_count,
                "active_replicas": active,
                "pending_rebuild_tasks": pending_rebuilds,
                "restore_status": "available" if healthy and pending_rebuilds == 0 else "degraded_rebuilding",
            }
        )
    logical_bytes = sum(o.size_bytes for o in objects)
    return {
        "customer_id": customer.id,
        "logical_gb": round(logical_bytes / (1024**3), 4),
        "object_count": len(objects),
        "objects": rows,
        "invoice_estimate": estimate_monthly_invoice_cents(db, customer.id),
    }


@router.post("/buckets")
def create_bucket_legacy(
    body: BucketCreate,
    customer: Customer = Depends(get_customer),
    db: Session = Depends(get_db),
):
    tier = "edge_standard" if settings.enforce_single_tier else body.tier
    bucket = StorageBucket(customer_id=customer.id, name=body.name, tier=tier)
    db.add(bucket)
    db.commit()
    db.refresh(bucket)
    return {"id": bucket.id, "name": bucket.name, "tier": bucket.tier}


@router.put("/buckets/{bucket_name}/objects/{object_key:path}", response_model=ObjectPutResponse)
async def put_object(
    bucket_name: str,
    object_key: str,
    file: UploadFile = File(...),
    customer: Customer = Depends(get_customer),
    db: Session = Depends(get_db),
):
    bucket = db.scalar(
        select(StorageBucket).where(
            StorageBucket.customer_id == customer.id,
            StorageBucket.name == bucket_name,
        )
    )
    if not bucket:
        raise HTTPException(status_code=404, detail="Bucket not found")

    data = await file.read()
    digest = hashlib.sha256(data).hexdigest()
    if is_blocked(db, digest):
        raise HTTPException(status_code=451, detail="Content blocked by acceptable use policy")

    obj = ingest_object(db, bucket=bucket, object_key=object_key, plaintext=data)
    record_put(db, customer_id=customer.id, bucket=bucket, size_bytes=len(data))
    db.commit()
    db.refresh(obj)

    placements = placement_count(db, obj.id)

    return ObjectPutResponse(
        object_id=obj.id,
        bucket=bucket_name,
        key=object_key,
        size_bytes=obj.size_bytes,
        replica_count=obj.replica_count,
        shard_count=obj.shard_count,
        encoding=obj.encoding,
        placements_created=placements,
        placement_hint=placement_note_for_object(obj.replica_count, obj.encoding),
    )


@router.get("/buckets/{bucket_name}/objects/{object_key:path}")
def get_object(
    bucket_name: str,
    object_key: str,
    relay_bytes: int = 0,
    customer: Customer = Depends(get_customer),
    db: Session = Depends(get_db),
):
    bucket = db.scalar(
        select(StorageBucket).where(
            StorageBucket.customer_id == customer.id,
            StorageBucket.name == bucket_name,
        )
    )
    if not bucket:
        raise HTTPException(status_code=404, detail="Bucket not found")

    obj = db.scalar(
        select(StorageObject).where(
            StorageObject.bucket_id == bucket.id,
            StorageObject.object_key == object_key,
        )
    )
    if not obj:
        raise HTTPException(status_code=404, detail="Object not found")

    active = count_active_replicas(db, obj)
    if active < max(1, obj.replica_count // 2):
        raise HTTPException(status_code=503, detail="Insufficient active replicas; rebuild in progress")

    ciphertext_bundle = reconstruct_object(db, obj)
    plaintext = decrypt_object_payload(ciphertext_bundle, obj.wrapped_dek)

    record_get(
        db,
        customer_id=customer.id,
        bucket_id=bucket.id,
        egress_bytes=len(plaintext),
        relay_bytes=max(0, relay_bytes),
    )
    db.commit()
    return Response(content=plaintext, media_type="application/octet-stream")