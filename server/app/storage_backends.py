"""Blob storage: local (dev), S3-compatible, GCS, or Azure."""

from app.blob_store import BlobStore, get_blob_store
from app.config import settings


class S3BlobStore:
    """S3-compatible backend — requires boto3."""

    def __init__(self) -> None:
        import boto3

        if not settings.s3_bucket:
            raise RuntimeError("S3_BUCKET required for s3 blob backend")
        self._bucket = settings.s3_bucket
        self._client = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint_url,
            aws_access_key_id=settings.s3_access_key,
            aws_secret_access_key=settings.s3_secret_key,
        )

    def write(self, blob_key: str, data: bytes) -> str:
        self._client.put_object(Bucket=self._bucket, Key=blob_key, Body=data)
        return blob_key

    def read(self, blob_key: str) -> bytes:
        obj = self._client.get_object(Bucket=self._bucket, Key=blob_key)
        return obj["Body"].read()

    def delete(self, blob_key: str) -> None:
        self._client.delete_object(Bucket=self._bucket, Key=blob_key)

    def size(self, blob_key: str) -> int:
        meta = self._client.head_object(Bucket=self._bucket, Key=blob_key)
        return int(meta["ContentLength"])


class GCSBlobStore:
    def __init__(self) -> None:
        from google.cloud import storage as gcs

        if not settings.gcs_bucket:
            raise RuntimeError("GCS_BUCKET required for gcs blob backend")
        if settings.gcs_credentials_json:
            self._client = gcs.Client.from_service_account_json(settings.gcs_credentials_json)
        else:
            self._client = gcs.Client()
        self._bucket = self._client.bucket(settings.gcs_bucket)

    def write(self, blob_key: str, data: bytes) -> str:
        self._bucket.blob(blob_key).upload_from_string(data)
        return blob_key

    def read(self, blob_key: str) -> bytes:
        return self._bucket.blob(blob_key).download_as_bytes()

    def delete(self, blob_key: str) -> None:
        self._bucket.blob(blob_key).delete()

    def size(self, blob_key: str) -> int:
        return int(self._bucket.blob(blob_key).size or 0)


class AzureBlobStore:
    def __init__(self) -> None:
        from azure.storage.blob import BlobServiceClient

        if not settings.azure_connection_string or not settings.azure_container:
            raise RuntimeError("AZURE_CONNECTION_STRING and AZURE_CONTAINER required")
        self._container = settings.azure_container
        self._service = BlobServiceClient.from_connection_string(settings.azure_connection_string)
        self._client = self._service.get_container_client(self._container)

    def write(self, blob_key: str, data: bytes) -> str:
        self._client.upload_blob(blob_key, data, overwrite=True)
        return blob_key

    def read(self, blob_key: str) -> bytes:
        return self._client.download_blob(blob_key).readall()

    def delete(self, blob_key: str) -> None:
        self._client.delete_blob(blob_key)

    def size(self, blob_key: str) -> int:
        props = self._client.get_blob_client(blob_key).get_blob_properties()
        return int(props.size)


def get_storage_backend() -> BlobStore | S3BlobStore | GCSBlobStore | AzureBlobStore:
    backend = settings.blob_backend
    factories = {
        "s3": S3BlobStore,
        "gcs": GCSBlobStore,
        "azure": AzureBlobStore,
    }
    if backend in factories:
        try:
            return factories[backend]()
        except Exception:
            pass
    return get_blob_store()