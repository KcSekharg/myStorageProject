"""DEK wrapping: local (dev), AWS KMS, GCP KMS, or Azure Key Vault."""

import base64

from app.config import settings

_PROVIDER_PREFIX = {
    "aws": "aws:",
    "gcp": "gcp:",
    "azure": "azure:",
}


def wrap_dek(dek: bytes) -> str:
    provider = settings.kms_provider
    if provider == "local":
        from app.services import crypto as local

        return local.wrap_dek(dek)
    if provider == "aws":
        return _PROVIDER_PREFIX["aws"] + _aws_wrap(dek)
    if provider == "gcp":
        return _PROVIDER_PREFIX["gcp"] + _gcp_wrap(dek)
    if provider == "azure":
        return _PROVIDER_PREFIX["azure"] + _azure_wrap(dek)
    raise RuntimeError(f"Unknown kms_provider={provider}")


def unwrap_dek(wrapped: str) -> bytes:
    if wrapped.startswith(_PROVIDER_PREFIX["aws"]):
        return _aws_unwrap(wrapped.removeprefix(_PROVIDER_PREFIX["aws"]))
    if wrapped.startswith(_PROVIDER_PREFIX["gcp"]):
        return _gcp_unwrap(wrapped.removeprefix(_PROVIDER_PREFIX["gcp"]))
    if wrapped.startswith(_PROVIDER_PREFIX["azure"]):
        return _azure_unwrap(wrapped.removeprefix(_PROVIDER_PREFIX["azure"]))
    from app.services import crypto as local

    return local.unwrap_dek(wrapped)


def _aws_wrap(dek: bytes) -> str:
    import boto3

    if not settings.aws_kms_key_id:
        raise RuntimeError("AWS_KMS_KEY_ID required")
    client = boto3.client("kms", region_name=settings.aws_region)
    resp = client.encrypt(KeyId=settings.aws_kms_key_id, Plaintext=dek)
    return base64.b64encode(resp["CiphertextBlob"]).decode("ascii")


def _aws_unwrap(blob_b64: str) -> bytes:
    import boto3

    client = boto3.client("kms", region_name=settings.aws_region)
    blob = base64.b64decode(blob_b64.encode("ascii"))
    return client.decrypt(CiphertextBlob=blob)["Plaintext"]


def _gcp_wrap(dek: bytes) -> str:
    from google.cloud import kms as gcpkms

    if not settings.gcp_kms_key_name:
        raise RuntimeError("GCP_KMS_KEY_NAME required")
    client = gcpkms.KeyManagementServiceClient()
    resp = client.encrypt(request={"name": settings.gcp_kms_key_name, "plaintext": dek})
    return base64.b64encode(resp.ciphertext).decode("ascii")


def _gcp_unwrap(blob_b64: str) -> bytes:
    from google.cloud import kms as gcpkms

    client = gcpkms.KeyManagementServiceClient()
    blob = base64.b64decode(blob_b64.encode("ascii"))
    resp = client.decrypt(request={"name": settings.gcp_kms_key_name, "ciphertext": blob})
    return resp.plaintext


def _azure_wrap(dek: bytes) -> str:
    from azure.identity import DefaultAzureCredential
    from azure.keyvault.keys.crypto import CryptographyClient, EncryptionAlgorithm

    if not settings.azure_keyvault_key_id:
        raise RuntimeError("AZURE_KEYVAULT_KEY_ID required")
    credential = DefaultAzureCredential()
    client = CryptographyClient(settings.azure_keyvault_key_id, credential)
    result = client.encrypt(EncryptionAlgorithm.rsa_oaep_256, dek)
    return base64.b64encode(result.ciphertext).decode("ascii")


def _azure_unwrap(blob_b64: str) -> bytes:
    from azure.identity import DefaultAzureCredential
    from azure.keyvault.keys.crypto import CryptographyClient, EncryptionAlgorithm

    credential = DefaultAzureCredential()
    client = CryptographyClient(settings.azure_keyvault_key_id, credential)
    blob = base64.b64decode(blob_b64.encode("ascii"))
    result = client.decrypt(EncryptionAlgorithm.rsa_oaep_256, blob)
    return result.plaintext