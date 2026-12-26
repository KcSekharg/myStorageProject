from functools import lru_cache
from pathlib import Path

from app.config import settings


@lru_cache(maxsize=1)
def get_blob_store() -> "BlobStore":
    return BlobStore()


class BlobStore:
    def __init__(self, root: Path | None = None):
        self.root = root or settings.blob_dir
        self.root.mkdir(parents=True, exist_ok=True)

    def path_for(self, blob_key: str) -> Path:
        safe = blob_key.replace("/", "_")
        return self.root / safe

    def write(self, blob_key: str, data: bytes) -> Path:
        path = self.path_for(blob_key)
        path.write_bytes(data)
        return path

    def read(self, blob_key: str) -> bytes:
        return self.path_for(blob_key).read_bytes()

    def delete(self, blob_key: str) -> None:
        path = self.path_for(blob_key)
        if path.exists():
            path.unlink()

    def size(self, blob_key: str) -> int:
        path = self.path_for(blob_key)
        return path.stat().st_size if path.exists() else 0