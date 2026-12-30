"""Quick startup test — verifies DB tables are created correctly."""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Override env for SQLite testing
os.environ.setdefault("DATABASE_URL_DIRECT", "sqlite+aiosqlite:///./provenance_dev.db")
os.environ.setdefault("DATABASE_URL_POOLER", "sqlite+aiosqlite:///./provenance_dev.db")
os.environ.setdefault("JWT_SECRET", "83c405e32246416c21dddc85b558af20ad8b377dba59a760e6a50680241a39cbbda734f66149f0b3193a4bc2eec8f4b97239086cae74906a4666693b30d3f85b")
os.environ.setdefault("AUDIT_HMAC_KEY", "f4804331c223d2ee3392b7023b5d74cd6d55605e691432b77b624a3d38aef3ac7f8235e36904759145a59bf55f77c1390d4df9dcdbf5fd219bd49c7ffb327345")
os.environ.setdefault("ED25519_PRIVATE_KEY", "qWbEv8cePnF19MRA/JJMaUGBGVALWJfh7Eyz6u9oBB0=")
os.environ.setdefault("ED25519_PUBLIC_KEY", "lZdc7yQ+w0+tajcDZJ7Nkdq348jgckpvNv8Kbf5jJ5E=")
os.environ.setdefault("AES_ENCRYPTION_KEY", "oZ3LHgugYwBXAK6lFdbTQKfg9667sZx8zV4FprCoeEY=")
os.environ.setdefault("CORS_ORIGINS", "http://localhost:5173")
os.environ.setdefault("SECURE_STORAGE_PATH", "./secure_storage")
os.environ.setdefault("ENV", "development")


async def main():
    from app.main import app
    from app.db import engine, Base
    from sqlalchemy import text

    print("\n=== PROVENANCE Backend Startup Test ===\n")

    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✓ All SQLAlchemy models applied to database")

    # List tables
    async with engine.connect() as conn:
        result = await conn.execute(
            text("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
        )
        tables = [r[0] for r in result.fetchall()]

    print(f"✓ Tables created ({len(tables)}): {', '.join(tables)}")

    # Verify route count
    print(f"✓ FastAPI routes registered: {len(app.routes)}")

    # Test security modules
    from app.security.passwords import hash_password, verify_password
    h = hash_password("test_password")
    assert verify_password(h, "test_password"), "Password verify failed"
    assert not verify_password(h, "wrong"), "Password verify should fail"
    print("✓ Argon2id hash/verify working")

    # Test SHA-256 fingerprinting
    from app.services.fingerprint import compute_sha256_bytes
    test_hash = compute_sha256_bytes(b"hello world")
    assert test_hash == "b94d27b9934d3e08a52e52d7da7dabfac484efe04294e576f9a3d1ed4a8d4c3a", \
        f"SHA-256 mismatch: {test_hash}"
    # Use a known correct hash
    import hashlib
    expected = hashlib.sha256(b"hello world").hexdigest()
    assert test_hash == expected
    print("✓ SHA-256 fingerprinting working")

    # Test AES encryption
    import tempfile
    from app.services.encryption import encrypt_file, decrypt_file
    with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as tmp:
        tmp.write(b"PROVENANCE test evidence content")
        tmp_path = tmp.name
    enc_path = tmp_path + ".enc"
    try:
        encrypt_file(tmp_path, enc_path)
        decrypted = decrypt_file(enc_path)
        assert decrypted == b"PROVENANCE test evidence content"
        print("✓ AES-256-GCM encrypt/decrypt working")
    finally:
        os.unlink(tmp_path)
        if os.path.exists(enc_path):
            os.unlink(enc_path)

    # Test JWT
    from app.security.jwt import create_access_token, decode_token
    token = create_access_token("test-user-id", "officer")
    payload = decode_token(token)
    assert payload["role"] == "officer"
    print("✓ JWT create/decode working")

    # Test HMAC audit chain
    from app.services.audit import _compute_audit_hash, GENESIS_HASH
    h1 = _compute_audit_hash(GENESIS_HASH, {"event": "test"})
    h2 = _compute_audit_hash(h1, {"event": "test2"})
    assert h1 != h2
    assert len(h1) == 64
    print("✓ HMAC audit chain working")

    await engine.dispose()

    print("\n=== All checks passed ✓ ===")
    print("Backend is ready to start.\n")
    print("Next steps:")
    print("  1. Fill in Supabase URLs in .env")
    print("  2. Run: alembic upgrade head")
    print("  3. Run: python scripts/create_admin.py")
    print("  4. Run: uvicorn app.main:app --reload --port 8000")


if __name__ == "__main__":
    asyncio.run(main())
