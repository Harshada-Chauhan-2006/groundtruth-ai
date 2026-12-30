"""Optional AWS S3 copy of PDFs. Does nothing unless S3_BUCKET is set."""
from pathlib import Path

from backend import config


def _client():
    import boto3

    return boto3.client("s3")


def backup(path: Path) -> None:
    if config.S3_BUCKET:
        _client().upload_file(str(path), config.S3_BUCKET, f"pdfs/{path.name}")


def remove(name: str) -> None:
    if config.S3_BUCKET:
        _client().delete_object(Bucket=config.S3_BUCKET, Key=f"pdfs/{name}")
