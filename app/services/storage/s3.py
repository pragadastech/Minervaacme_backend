"""S3-compatible storage backend."""

from typing import BinaryIO

import boto3

from app.core.config import settings
from app.services.storage.base import StorageBackend


class S3Storage(StorageBackend):
    def __init__(self) -> None:
        self.client = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint_url,
            aws_access_key_id=settings.s3_access_key,
            aws_secret_access_key=settings.s3_secret_key,
            region_name=settings.s3_region,
        )
        self.bucket = settings.s3_bucket
        if not self.bucket:
            raise RuntimeError("S3_BUCKET is required when STORAGE_BACKEND=s3")

    async def save(self, *, key: str, fileobj: BinaryIO, content_type: str) -> str:
        self.client.upload_fileobj(
            fileobj,
            self.bucket,
            key,
            ExtraArgs={"ContentType": content_type},
        )
        if settings.s3_endpoint_url:
            return f"{settings.s3_endpoint_url.rstrip('/')}/{self.bucket}/{key}"
        return f"https://{self.bucket}.s3.{settings.s3_region}.amazonaws.com/{key}"

    async def delete(self, *, key: str) -> None:
        self.client.delete_object(Bucket=self.bucket, Key=key)
