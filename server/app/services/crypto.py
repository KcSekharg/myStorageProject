import base64
import hashlib
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.config import settings


def _master_key() -> bytes:
    return hashlib.sha256(settings.secret_key.encode()).digest()


def generate_dek() -> bytes:
    return os.urandom(32)


def wrap_dek(dek: bytes) -> str:
    nonce = os.urandom(12)
    wrapped = AESGCM(_master_key()).encrypt(nonce, dek, None)
    return base64.b64encode(nonce + wrapped).decode("ascii")


def unwrap_dek(wrapped_b64: str) -> bytes:
    raw = base64.b64decode(wrapped_b64.encode("ascii"))
    nonce, ciphertext = raw[:12], raw[12:]
    return AESGCM(_master_key()).decrypt(nonce, ciphertext, None)


def encrypt_with_dek(plaintext: bytes, dek: bytes) -> bytes:
    nonce = os.urandom(12)
    ciphertext = AESGCM(dek).encrypt(nonce, plaintext, None)
    return nonce + ciphertext


def decrypt_with_dek(payload: bytes, dek: bytes) -> bytes:
    nonce, ciphertext = payload[:12], payload[12:]
    return AESGCM(dek).decrypt(nonce, ciphertext, None)


def encrypt_blob(plaintext: bytes, dek: bytes | None = None) -> tuple[bytes, str]:
    """Returns ciphertext bytes and wrapped DEK for storage metadata."""
    from app.services import kms

    key = dek or generate_dek()
    return encrypt_with_dek(plaintext, key), kms.wrap_dek(key)


def decrypt_blob(payload: bytes, wrapped_dek: str) -> bytes:
    from app.services import kms

    dek = kms.unwrap_dek(wrapped_dek)
    return decrypt_with_dek(payload, dek)


def decrypt_object_payload(payload: bytes, wrapped_dek: str | None) -> bytes:
    if wrapped_dek:
        return decrypt_blob(payload, wrapped_dek)
    # Legacy objects: ciphertext encrypted with platform master-derived key.
    return decrypt_with_dek(payload, _master_key())


def digest_range(blob: bytes, offset: int, length: int, nonce: str) -> str:
    end = min(len(blob), offset + length)
    piece = blob[offset:end]
    raw = nonce.encode() + piece
    return hashlib.sha256(raw).hexdigest()