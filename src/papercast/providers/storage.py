from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Protocol

import boto3
from botocore.client import Config

from papercast.config import Settings


class Storage(Protocol):
    def put(self, key: str, data: bytes, content_type: str) -> None: ...
    def get(self, key: str) -> bytes: ...
    def delete(self, key: str) -> None: ...
    def head(self, key: str) -> dict[str, object]: ...
    def presigned_download(self, key: str, expires: int = 300) -> str: ...


class LocalStorage:
    def __init__(self, root: Path | None = None) -> None:
        root = root or Path(tempfile.gettempdir()) / "papercast-objects"
        self.root = root.resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        path = (self.root / key).resolve()
        if self.root not in path.parents:
            raise ValueError("invalid object key")
        return path

    def put(self, key: str, data: bytes, content_type: str) -> None:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def get(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def delete(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)

    def head(self, key: str) -> dict[str, object]:
        return {"ContentLength": self._path(key).stat().st_size}

    def presigned_download(self, key: str, expires: int = 300) -> str:
        return f"/internal/media/{key}"


class S3Storage:
    def __init__(self, settings: Settings) -> None:
        self.bucket = settings.s3_bucket
        self.client = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint_url,
            region_name=settings.s3_region,
            aws_access_key_id=settings.s3_access_key_id,
            aws_secret_access_key=settings.s3_secret_access_key,
            config=Config(
                s3={"addressing_style": "path" if settings.s3_force_path_style else "virtual"}
            ),
        )

    def put(self, key: str, data: bytes, content_type: str) -> None:
        self.client.put_object(Bucket=self.bucket, Key=key, Body=data, ContentType=content_type)

    def get(self, key: str) -> bytes:
        return self.client.get_object(Bucket=self.bucket, Key=key)["Body"].read()

    def delete(self, key: str) -> None:
        self.client.delete_object(Bucket=self.bucket, Key=key)

    def head(self, key: str) -> dict[str, object]:
        return self.client.head_object(Bucket=self.bucket, Key=key)

    def presigned_download(self, key: str, expires: int = 300) -> str:
        return str(
            self.client.generate_presigned_url(
                "get_object", Params={"Bucket": self.bucket, "Key": key}, ExpiresIn=expires
            )
        )


def build_storage(settings: Settings) -> Storage:
    if settings.env == "test" or settings.s3_endpoint_url is None:
        return LocalStorage()
    return S3Storage(settings)
