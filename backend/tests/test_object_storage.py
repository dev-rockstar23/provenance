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


class FakeR2Client:
    def __init__(self):
        self.objects = {}

    def upload_file(self, local_path, bucket, key):
        self.objects[(bucket, key)] = Path(local_path).read_bytes()

    def get_object(self, Bucket, Key):
        return {"Body": io.BytesIO(self.objects[(Bucket, Key)])}


@pytest.mark.asyncio
async def test_r2_storage_round_trip_uses_r2_reference(tmp_path, monkeypatch):
    client = FakeR2Client()
    monkeypatch.setattr(object_storage.settings, "STORAGE_BACKEND", "r2")
    monkeypatch.setattr(object_storage.settings, "R2_BUCKET_NAME", "evidence")
    monkeypatch.setattr(object_storage, "_r2_client", lambda: client)
    source = tmp_path / "encrypted.bin"
    source.write_bytes(b"encrypted evidence")

    storage_reference = await object_storage.store_file(str(source), "evidence/item-1")

    assert storage_reference == "r2://evidence/item-1"
    assert await object_storage.read_file(storage_reference) == b"encrypted evidence"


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
