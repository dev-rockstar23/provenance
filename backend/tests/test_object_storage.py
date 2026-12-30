import io
import os
from pathlib import Path

import pytest

os.environ.setdefault("DATABASE_URL_DIRECT", "sqlite+aiosqlite:///./test_storage.db")
os.environ.setdefault("DATABASE_URL_POOLER", "sqlite+aiosqlite:///./test_storage.db")
os.environ.setdefault("JWT_SECRET", "test_jwt_secret_minimum_64_chars_abcdefghijklmnopqrstuvwxyz_1234567")
os.environ.setdefault("AUDIT_HMAC_KEY", "test_hmac_key_minimum_64_chars_abcdefghijklmnopqrstuvwxyz_123456789")
os.environ.setdefault("ED25519_PRIVATE_KEY", "qWbEv8cePnF19MRA/JJMaUGBGVALWJfh7Eyz6u9oBB0=")
os.environ.setdefault("ED25519_PUBLIC_KEY", "lZdc7yQ+w0+tajcDZJ7Nkdq348jgckpvNv8Kbf5jJ5E=")
os.environ.setdefault("AES_ENCRYPTION_KEY", "oZ3LHgugYwBXAK6lFdbTQKfg9667sZx8zV4FprCoeEY=")
os.environ.setdefault("SECURE_STORAGE_PATH", "./test_secure_storage")

from app.services import object_storage
from app.services.encryption import decrypt_bytes, encrypt_file


class FakeS3Client:
    def __init__(self):
        self.objects = {}

    def upload_file(self, local_path, bucket, key):
        self.objects[(bucket, key)] = Path(local_path).read_bytes()

    def get_object(self, Bucket, Key):
        return {"Body": io.BytesIO(self.objects[(Bucket, Key)])}

    def put_object(self, Bucket, Key, Body):
        self.objects[(Bucket, Key)] = Body

    def delete_object(self, Bucket, Key):
        del self.objects[(Bucket, Key)]


@pytest.mark.asyncio
async def test_r2_storage_round_trip_uses_r2_reference(tmp_path, monkeypatch):
    client = FakeS3Client()
    monkeypatch.setattr(object_storage.settings, "STORAGE_BACKEND", "r2")
    monkeypatch.setattr(object_storage.settings, "R2_BUCKET_NAME", "evidence")
    monkeypatch.setattr(object_storage, "_r2_client", lambda: client)
    source = tmp_path / "encrypted.bin"
    source.write_bytes(b"encrypted evidence")

    storage_reference = await object_storage.store_file(str(source), "evidence/item-1")

    assert storage_reference == "r2://evidence/item-1"
    assert await object_storage.read_file(storage_reference) == b"encrypted evidence"


@pytest.mark.asyncio
async def test_supabase_storage_round_trip_uses_supabase_reference(tmp_path, monkeypatch):
    client = FakeS3Client()
    monkeypatch.setattr(object_storage.settings, "STORAGE_BACKEND", "supabase")
    monkeypatch.setattr(
        object_storage.settings, "SUPABASE_STORAGE_BUCKET_NAME", "evidence"
    )
    monkeypatch.setattr(object_storage, "_supabase_storage_client", lambda: client)
    source = tmp_path / "encrypted.bin"
    source.write_bytes(b"encrypted evidence")

    storage_reference = await object_storage.store_file(str(source), "evidence/item-1")

    assert storage_reference == "supabase://evidence/item-1"
    assert object_storage.is_object_storage_reference(storage_reference)
    assert await object_storage.read_file(storage_reference) == b"encrypted evidence"


@pytest.mark.asyncio
async def test_supabase_storage_health_check_writes_and_deletes_object(monkeypatch):
    client = FakeS3Client()
    monkeypatch.setattr(object_storage.settings, "STORAGE_BACKEND", "supabase")
    monkeypatch.setattr(
        object_storage.settings, "SUPABASE_STORAGE_BUCKET_NAME", "evidence"
    )
    monkeypatch.setattr(object_storage, "_supabase_storage_client", lambda: client)

    await object_storage.check_storage_health()

    assert client.objects == {}


def test_supabase_client_uses_configured_endpoint_and_region(monkeypatch):
    captured = {}

    def fake_boto_client(service_name, **kwargs):
        captured["service_name"] = service_name
        captured.update(kwargs)
        return object()

    monkeypatch.setattr(object_storage.boto3, "client", fake_boto_client)
    monkeypatch.setattr(
        object_storage.settings,
        "SUPABASE_STORAGE_ENDPOINT",
        "https://project.storage.supabase.co/storage/v1/s3/",
    )
    monkeypatch.setattr(object_storage.settings, "SUPABASE_STORAGE_REGION", "ap-south-1")
    monkeypatch.setattr(
        object_storage.settings, "SUPABASE_STORAGE_ACCESS_KEY_ID", "access-key"
    )
    monkeypatch.setattr(
        object_storage.settings, "SUPABASE_STORAGE_SECRET_ACCESS_KEY", "secret-key"
    )
    object_storage._supabase_storage_client.cache_clear()
    try:
        object_storage._supabase_storage_client()
    finally:
        object_storage._supabase_storage_client.cache_clear()

    assert captured["service_name"] == "s3"
    assert captured["endpoint_url"] == (
        "https://project.storage.supabase.co/storage/v1/s3"
    )
    assert captured["region_name"] == "ap-south-1"
    assert captured["config"].s3["addressing_style"] == "path"


@pytest.mark.asyncio
async def test_local_storage_returns_absolute_path(tmp_path, monkeypatch):
    monkeypatch.setattr(object_storage.settings, "STORAGE_BACKEND", "local")
    source = tmp_path / "report.pdf"
    source.write_bytes(b"report")

    storage_reference = await object_storage.store_file(str(source), "reports/report.pdf")

    assert storage_reference == str(source.resolve())
    assert await object_storage.read_file(storage_reference) == b"report"


def test_decrypt_bytes_reads_existing_encryption_format(tmp_path):
    encrypted_path = tmp_path / "evidence.bin"
    encrypt_file_input = tmp_path / "plain.bin"
    encrypt_file_input.write_bytes(b"original evidence")
    encrypt_file(str(encrypt_file_input), str(encrypted_path))

    assert decrypt_bytes(encrypted_path.read_bytes()) == b"original evidence"
