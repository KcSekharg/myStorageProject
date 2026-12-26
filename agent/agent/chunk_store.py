import hashlib
import json
from pathlib import Path

import httpx

from agent.config import settings


class ChunkStore:
    """Stores encrypted replica blobs locally and answers proof-of-storage challenges."""

    def __init__(self, root: Path | None = None):
        self.root = root or (settings.state_dir / "chunks")
        self.root.mkdir(parents=True, exist_ok=True)
        self.manifest = self.root / "manifest.json"
        self._manifest_cache: dict | None = None

    def _read(self) -> dict:
        if self._manifest_cache is not None:
            return self._manifest_cache
        if not self.manifest.exists():
            self._manifest_cache = {}
            return self._manifest_cache
        self._manifest_cache = json.loads(self.manifest.read_text(encoding="utf-8"))
        return self._manifest_cache

    def _write(self, data: dict) -> None:
        self._manifest_cache = data
        self.manifest.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def sync_assignments(self, assignments: list[dict], http: httpx.Client) -> int:
        if not assignments:
            return 0
        data = self._read()
        applied = 0
        dirty = False
        for item in assignments:
            assignment_id = item["assignment_id"]
            path = self.root / f"{assignment_id}.bin"
            expected_size = item.get("size_bytes", 0)
            if not path.exists() or path.stat().st_size != expected_size:
                url = item.get("download_url", "")
                resp = http.get(url, timeout=120.0)
                resp.raise_for_status()
                path.write_bytes(resp.content)
            if data.get(assignment_id) != item:
                data[assignment_id] = item
                dirty = True
            applied += 1
        if dirty:
            self._write(data)
        return applied

    @staticmethod
    def challenge_digest(blob: bytes, offset: int, length: int, nonce: str) -> str:
        end = min(len(blob), offset + length)
        piece = blob[offset:end]
        return hashlib.sha256(nonce.encode() + piece).hexdigest()

    def answer_challenges(self, challenges: list[dict]) -> list[dict]:
        if not challenges:
            return []
        answers: list[dict] = []
        for ch in challenges:
            path = self.root / f"{ch['assignment_id']}.bin"
            if not path.exists():
                continue
            with path.open("rb") as fh:
                fh.seek(ch["byte_offset"])
                piece = fh.read(ch["byte_length"])
            digest = hashlib.sha256(ch["nonce"].encode() + piece).hexdigest()
            answers.append({"challenge_id": ch["challenge_id"], "response_digest": digest})
        return answers