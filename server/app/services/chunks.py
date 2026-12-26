import hashlib
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import ChunkAssignment, ObjectChunk, StorageBucket, StorageObject
from app.services.crypto import encrypt_blob
from app.services.placement import assign_replicas_for_chunk, tier_replica_plan
from app.storage_backends import get_storage_backend


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def ingest_object(
    db: Session,
    *,
    bucket: StorageBucket,
    object_key: str,
    plaintext: bytes,
) -> StorageObject:
    plan = tier_replica_plan(bucket.tier)
    ciphertext, wrapped_dek = encrypt_blob(plaintext)

    obj = StorageObject(
        bucket_id=bucket.id,
        object_key=object_key,
        size_bytes=len(plaintext),
        content_sha256=_sha256(plaintext),
        encoding=plan["encoding"],
        shard_count=plan["shard_count"],
        replica_count=plan["replica_count"],
        wrapped_dek=wrapped_dek,
    )
    db.add(obj)
    db.flush()

    store = get_storage_backend()
    shards = _split_shards(ciphertext, plan["shard_count"])

    for index, shard in enumerate(shards):
        blob_key = f"{obj.id}/{index}-{uuid4().hex}"
        checksum = _sha256(shard)
        store.write(blob_key, shard)
        chunk = ObjectChunk(
            object_id=obj.id,
            chunk_index=index,
            size_bytes=len(shard),
            checksum_sha256=checksum,
            blob_key=blob_key,
        )
        db.add(chunk)
        db.flush()
        assign_replicas_for_chunk(db, chunk, plan["replica_count"])

    db.flush()
    return obj


def placement_count(db: Session, object_id: str) -> int:
    return (
        db.scalar(
            select(func.count())
            .select_from(ChunkAssignment)
            .join(ObjectChunk, ObjectChunk.id == ChunkAssignment.chunk_id)
            .where(ObjectChunk.object_id == object_id)
        )
        or 0
    )


def _split_shards(data: bytes, shard_count: int) -> list[bytes]:
    if shard_count <= 1:
        return [data]
    size = len(data)
    base = size // shard_count
    rem = size % shard_count
    shards: list[bytes] = []
    cursor = 0
    for i in range(shard_count):
        extra = 1 if i < rem else 0
        end = cursor + base + extra
        shards.append(data[cursor:end])
        cursor = end
    return shards


def reconstruct_object(db: Session, obj: StorageObject) -> bytes:
    chunks = db.scalars(
        select(ObjectChunk).where(ObjectChunk.object_id == obj.id).order_by(ObjectChunk.chunk_index)
    ).all()
    store = get_storage_backend()
    return b"".join(store.read(c.blob_key) for c in chunks)