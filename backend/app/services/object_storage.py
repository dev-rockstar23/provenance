"""Local, Cloudflare R2, and Supabase Storage for encrypted evidence and reports."""
import asyncio
import tempfile
from functools import lru_cache
from pathlib import Path
from uuid import uuid4

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.config import settings


class StorageError(RuntimeError):
    """Storage is unavailable or misconfigured."""


def is_r2_reference(storage_reference: str) -> bool:
    return storage_reference.startswith("r2://")


def is_supabase_reference(storage_reference: str) -> bool:
    return storage_reference.startswith("supabase://")


def is_object_storage_reference(storage_reference: str) -> bool:
    return is_r2_reference(storage_reference) or is_supabase_reference(storage_reference)


def _validate_object_key(object_key: str) -> str:
    key = object_key.strip("/")
    if not key or any(part in ("", ".", "..") for part in key.split("/")):
        raise ValueError("Invalid object storage key")
    return key


def _bucket_name() -> str:
    bucket_name = settings.R2_BUCKET_NAME.strip()
    if not bucket_name:
        raise StorageError("R2_BUCKET_NAME is required when STORAGE_BACKEND=r2")
    return bucket_name


@lru_cache(maxsize=1)
def _r2_client():
    account_id = settings.R2_ACCOUNT_ID.strip()
    access_key_id = settings.R2_ACCESS_KEY_ID.strip()
    secret_access_key = settings.R2_SECRET_ACCESS_KEY
    if not account_id or not access_key_id or not secret_access_key:
        raise StorageError("R2 credentials are incomplete")

    return boto3.client(
        "s3",
        endpoint_url=f"https://{account_id}.r2.cloudflarestorage.com",
        aws_access_key_id=access_key_id,
        aws_secret_access_key=secret_access_key,
        region_name="auto",
        config=Config(
            signature_version="s3v4",
            retries={"max_attempts": 3, "mode": "standard"},
        ),
    )


@lru_cache(maxsize=1)
def _supabase_storage_client():
    endpoint = settings.SUPABASE_STORAGE_ENDPOINT.strip().rstrip("/")
    region = settings.SUPABASE_STORAGE_REGION.strip()
    access_key_id = settings.SUPABASE_STORAGE_ACCESS_KEY_ID.strip()
    secret_access_key = settings.SUPABASE_STORAGE_SECRET_ACCESS_KEY
    if not endpoint.startswith("https://"):
        raise StorageError("SUPABASE_STORAGE_ENDPOINT must be an HTTPS S3 endpoint")
    if not region or not access_key_id or not secret_access_key:
        raise StorageError("Supabase Storage credentials are incomplete")

    return boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=access_key_id,
        aws_secret_access_key=secret_access_key,
        region_name=region,
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"},
            retries={"max_attempts": 3, "mode": "standard"},
        ),
    )


def _supabase_bucket_name() -> str:
    bucket_name = settings.SUPABASE_STORAGE_BUCKET_NAME.strip()
    if not bucket_name:
        raise StorageError(
            "SUPABASE_STORAGE_BUCKET_NAME is required when STORAGE_BACKEND=supabase"
        )
    return bucket_name


def _upload_to_r2(local_path: str, object_key: str) -> None:
    try:
        _r2_client().upload_file(local_path, _bucket_name(), object_key)
    except (BotoCoreError, ClientError, OSError) as exc:
        raise StorageError("R2 upload failed") from exc


def _upload_to_supabase(local_path: str, object_key: str) -> None:
    try:
        _supabase_storage_client().upload_file(
            local_path, _supabase_bucket_name(), object_key
        )
    except (BotoCoreError, ClientError, OSError) as exc:
        raise StorageError("Supabase Storage upload failed") from exc


def _read_from_r2(object_key: str) -> bytes:
    try:
        response = _r2_client().get_object(Bucket=_bucket_name(), Key=object_key)
        body = response["Body"]
        try:
            return body.read()
        finally:
            body.close()
    except ClientError as exc:
        error_code = exc.response.get("Error", {}).get("Code")
        if error_code in ("NoSuchKey", "404"):
            raise FileNotFoundError(object_key) from exc
        raise StorageError("R2 download failed") from exc
    except (BotoCoreError, OSError) as exc:
        raise StorageError("R2 download failed") from exc


def _read_from_supabase(object_key: str) -> bytes:
    try:
        response = _supabase_storage_client().get_object(
            Bucket=_supabase_bucket_name(), Key=object_key
        )
        body = response["Body"]
        try:
            return body.read()
        finally:
            body.close()
    except ClientError as exc:
        error_code = exc.response.get("Error", {}).get("Code")
        if error_code in ("NoSuchKey", "404"):
            raise FileNotFoundError(object_key) from exc
        raise StorageError("Supabase Storage download failed") from exc
    except (BotoCoreError, OSError) as exc:
        raise StorageError("Supabase Storage download failed") from exc


async def store_file(local_path: str, object_key: str) -> str:
    """Persist a file and return its storage reference without deleting the source."""
    if settings.STORAGE_BACKEND == "local":
        return str(Path(local_path).resolve())
    if settings.STORAGE_BACKEND not in ("r2", "supabase"):
        raise StorageError(f"Unsupported storage backend: {settings.STORAGE_BACKEND}")

    key = _validate_object_key(object_key)
    if not Path(local_path).is_file():
        raise FileNotFoundError(local_path)
    if settings.STORAGE_BACKEND == "r2":
        await asyncio.to_thread(_upload_to_r2, local_path, key)
        return f"r2://{key}"
    await asyncio.to_thread(_upload_to_supabase, local_path, key)
    return f"supabase://{key}"


async def read_file(storage_reference: str) -> bytes:
    """Read a local file or an object referenced by a cloud-storage URI."""
    if is_r2_reference(storage_reference):
        key = _validate_object_key(storage_reference[len("r2://"):])
        return await asyncio.to_thread(_read_from_r2, key)
    if is_supabase_reference(storage_reference):
        key = _validate_object_key(storage_reference[len("supabase://"):])
        return await asyncio.to_thread(_read_from_supabase, key)
    return await asyncio.to_thread(Path(storage_reference).read_bytes)


def _check_local_storage() -> None:
    storage_path = Path(settings.SECURE_STORAGE_PATH).resolve()
    storage_path.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=storage_path, prefix=".health_check_") as test_file:
        test_file.write(b"ok")
        test_file.flush()


def _check_r2_storage() -> None:
    client = _r2_client()
    bucket_name = _bucket_name()
    key = f"health-check/{uuid4().hex}"
    try:
        client.put_object(Bucket=bucket_name, Key=key, Body=b"ok")
        client.delete_object(Bucket=bucket_name, Key=key)
    except (BotoCoreError, ClientError, OSError) as exc:
        raise StorageError("R2 health check failed") from exc


def _check_supabase_storage() -> None:
    client = _supabase_storage_client()
    bucket_name = _supabase_bucket_name()
    key = f"health-check/{uuid4().hex}"
    try:
        client.put_object(Bucket=bucket_name, Key=key, Body=b"ok")
        client.delete_object(Bucket=bucket_name, Key=key)
    except (BotoCoreError, ClientError, OSError) as exc:
        raise StorageError("Supabase Storage health check failed") from exc


async def check_storage_health() -> None:
    """Verify read/write access to the configured storage backend."""
    if settings.STORAGE_BACKEND == "local":
        await asyncio.to_thread(_check_local_storage)
    elif settings.STORAGE_BACKEND == "r2":
        await asyncio.to_thread(_check_r2_storage)
    elif settings.STORAGE_BACKEND == "supabase":
        await asyncio.to_thread(_check_supabase_storage)
    else:
        raise StorageError(f"Unsupported storage backend: {settings.STORAGE_BACKEND}")
