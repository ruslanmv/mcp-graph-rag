from __future__ import annotations
import logging
import os
from typing import Optional

import boto3
from botocore.client import Config

logger = logging.getLogger(__name__)

S3_ENDPOINT = os.getenv("S3_ENDPOINT", "http://minio:9000")
S3_REGION = os.getenv("S3_REGION", "us-east-1")
S3_ACCESS_KEY = os.getenv("S3_ACCESS_KEY", "minioadmin")
S3_SECRET_KEY = os.getenv("S3_SECRET_KEY", "minioadmin")
S3_BUCKET_ARTIFACTS = os.getenv("S3_BUCKET_ARTIFACTS", "artifacts")
S3_BUCKET_UPLOADS = os.getenv("S3_BUCKET_UPLOADS", "uploads")


class Storage:
    def __init__(self):
        session = boto3.session.Session()
        self.s3 = session.client(
            "s3",
            endpoint_url=S3_ENDPOINT,
            aws_access_key_id=S3_ACCESS_KEY,
            aws_secret_access_key=S3_SECRET_KEY,
            region_name=S3_REGION,
            config=Config(signature_version="s3v4"),
        )

    def _ensure_bucket(self, bucket: str) -> None:
        existing = {b["Name"] for b in self.s3.list_buckets().get("Buckets", [])}
        if bucket not in existing:
            self.s3.create_bucket(Bucket=bucket)

    def put_bytes(self, key: str, data: bytes, content_type: str = "application/octet-stream", bucket: Optional[str] = None) -> str:
        bkt = bucket or (S3_BUCKET_UPLOADS if key.startswith("uploads/") else S3_BUCKET_ARTIFACTS)
        self._ensure_bucket(bkt)
        self.s3.put_object(Bucket=bkt, Key=key, Body=data, ContentType=content_type)
        return f"s3://{bkt}/{key}"

    def presign_get(self, key: str, expires: int = 3600, bucket: Optional[str] = None) -> str:
        bkt = bucket or (S3_BUCKET_UPLOADS if key.startswith("uploads/") else S3_BUCKET_ARTIFACTS)
        self._ensure_bucket(bkt)
        return self.s3.generate_presigned_url(
            "get_object", Params={"Bucket": bkt, "Key": key}, ExpiresIn=int(expires)
        )
