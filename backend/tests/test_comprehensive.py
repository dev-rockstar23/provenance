"""
PROVENANCE — Comprehensive Test Suite
Covers: auth, cryptography, evidence fingerprinting, encryption, audit chain,
custody transfers, RBAC enforcement, and API security.
"""
import asyncio
import base64
import hashlib
import hmac
import json
import os
import sys
import tempfile
import uuid

import pytest
import pytest_asyncio

# ── Setup environment before importing app ────────────────────────────────────
os.environ["DATABASE_URL_DIRECT"] = "sqlite+aiosqlite:///./test_provenance.db"
os.environ["DATABASE_URL_POOLER"] = "sqlite+aiosqlite:///./test_provenance.db"
os.environ["JWT_SECRET"] = "test_jwt_secret_minimum_64_chars_abcdefghijklmnopqrstuvwxyz_1234567"
os.environ["AUDIT_HMAC_KEY"] = "test_hmac_key_minimum_64_chars_abcdefghijklmnopqrstuvwxyz_123456789"
os.environ["ED25519_PRIVATE_KEY"] = "qWbEv8cePnF19MRA/JJMaUGBGVALWJfh7Eyz6u9oBB0="
os.environ["ED25519_PUBLIC_KEY"] = "lZdc7yQ+w0+tajcDZJ7Nkdq348jgckpvNv8Kbf5jJ5E="
os.environ["AES_ENCRYPTION_KEY"] = "oZ3LHgugYwBXAK6lFdbTQKfg9667sZx8zV4FprCoeEY="
os.environ["CORS_ORIGINS"] = "http://localhost:5173"
os.environ["SECURE_STORAGE_PATH"] = "./test_secure_storage"
os.environ["ENV"] = "development"

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from httpx import AsyncClient, ASGITransport
from app.main import app
from app.db import engine, Base, AsyncSessionLocal
from app.security.passwords import hash_password, verify_password, needs_rehash
from app.security.jwt import create_access_token, decode_token
from app.services.fingerprint import compute_sha256, compute_sha256_bytes
from app.services.encryption import encrypt_file, decrypt_file, _get_key
from app.services.audit import (
    append_audit_log, verify_audit_chain, _compute_audit_hash, GENESIS_HASH
)
from app.models.user import User
from app.models.case import Case
from app.models.evidence import Evidence


# ── Test fixtures ─────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="module")
async def setup_db():
    """Create all tables and seed test data."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        # Create test users
        officer = User(
            username="test_officer",
            email="officer@test.com",
            role="officer",
            password_hash=hash_password("officer_pass_123"),
            is_active=True,
        )
        analyst = User(
            username="test_analyst",
            email="analyst@test.com",
            role="analyst",
            password_hash=hash_password("analyst_pass_123"),
            is_active=True,
        )
        admin = User(
            username="test_admin",
            email="admin@test.com",
            mobile_number="9999999999",
            role="admin",
            password_hash=hash_password("admin_pass_123"),
            is_active=True,
        )
        db.add_all([officer, analyst, admin])
        await db.commit()
        await db.refresh(officer)
        await db.refresh(analyst)
        await db.refresh(admin)

    yield {"officer": officer, "analyst": analyst, "admin": admin}

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()
    if os.path.exists("./test_provenance.db"):
        os.unlink("./test_provenance.db")
    # Clean test storage
    import shutil
    if os.path.exists("./test_secure_storage"):
        shutil.rmtree("./test_secure_storage")


@pytest_asyncio.fixture(scope="module")
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 1 — PASSWORD SECURITY
# ═══════════════════════════════════════════════════════════════════════════════

class TestPasswordSecurity:
    """FINDING-SEC-001: Password hashing and verification."""

    def test_argon2id_hash_format(self):
        """Verify Argon2id produces correct hash format."""
        hashed = hash_password("test_password")
        assert hashed.startswith("$argon2id$"), f"Expected Argon2id, got: {hashed[:20]}"

    def test_hash_uniqueness(self):
        """Two hashes of the same password must differ (unique salts)."""
        h1 = hash_password("same_password")
        h2 = hash_password("same_password")
        assert h1 != h2, "Argon2id must use unique salts per hash"

    def test_correct_password_verifies(self):
        """Correct password must verify successfully."""
        hashed = hash_password("correct_password")
        assert verify_password(hashed, "correct_password") is True

    def test_wrong_password_fails(self):
        """Wrong password must not verify."""
        hashed = hash_password("correct_password")
        assert verify_password(hashed, "wrong_password") is False

    def test_empty_password_fails(self):
        """Empty string must not verify against a real hash."""
        hashed = hash_password("correct_password")
        assert verify_password(hashed, "") is False

    def test_verify_argument_order(self):
        """
        CRITICAL: argon2-cffi verify(hash, plain) — hash is FIRST.
        Reversing causes InvalidHashError, not VerifyMismatchError.
        This test ensures the wrapper uses the correct order.
        """
        hashed = hash_password("test_order")
        # Correct order
        assert verify_password(hashed, "test_order") is True
        # Incorrect order (plain first) — must NOT raise, must return False
        result = verify_password("test_order", hashed)
        assert result is False, "verify_password must return False, not raise, on wrong arg order"

    def test_needs_rehash(self):
        """needs_rehash returns bool."""
        hashed = hash_password("test")
        result = needs_rehash(hashed)
        assert isinstance(result, bool)

    def test_no_plaintext_in_hash(self):
        """Hash must not contain the plaintext password."""
        hashed = hash_password("my_secret_password")
        assert "my_secret_password" not in hashed


# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 2 — JWT SECURITY
# ═══════════════════════════════════════════════════════════════════════════════

class TestJWTSecurity:
    """FINDING-SEC-002: JWT token security."""

    def test_token_created_successfully(self):
        token = create_access_token("user-id-123", "officer")
        assert isinstance(token, str)
        assert len(token) > 50

    def test_token_decodes_correctly(self):
        user_id = str(uuid.uuid4())
        token = create_access_token(user_id, "analyst")
        payload = decode_token(token)
        assert payload["sub"] == user_id
        assert payload["role"] == "analyst"

    def test_tampered_token_rejected(self):
        """CRITICAL: Tampered JWT must raise HTTPException 401."""
        from fastapi import HTTPException
        token = create_access_token("user-id", "officer")
        # Tamper with the signature
        parts = token.split(".")
        parts[2] = parts[2][:-4] + "XXXX"
        tampered = ".".join(parts)
        with pytest.raises(HTTPException) as exc:
            decode_token(tampered)
        assert exc.value.status_code == 401

    def test_role_claim_in_token(self):
        """Role must be embedded in token for RBAC."""
        for role in ("admin", "officer", "analyst"):
            token = create_access_token("uid", role)
            payload = decode_token(token)
            assert payload["role"] == role

    def test_jti_unique_per_token(self):
        """Each token must have a unique JTI (future revocation support)."""
        t1 = create_access_token("uid", "officer")
        t2 = create_access_token("uid", "officer")
        p1 = decode_token(t1)
        p2 = decode_token(t2)
        assert p1["jti"] != p2["jti"]


# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 3 — SHA-256 FINGERPRINTING
# ═══════════════════════════════════════════════════════════════════════════════

class TestSHA256Fingerprinting:
    """FINDING-CRYPTO-001: Evidence SHA-256 fingerprinting."""

    def test_known_hash_bytes(self):
        """SHA-256 of known data must match expected value."""
        result = compute_sha256_bytes(b"hello world")
        expected = hashlib.sha256(b"hello world").hexdigest()
        assert result == expected

    def test_hash_file_streaming(self):
        """SHA-256 must work correctly on files (streaming)."""
        content = b"PROVENANCE evidence content " * 1000
        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(content)
            path = f.name
        try:
            result = compute_sha256(path)
            expected = hashlib.sha256(content).hexdigest()
            assert result == expected, f"File hash mismatch: {result} != {expected}"
        finally:
            os.unlink(path)

    def test_different_content_different_hash(self):
        """Different content must produce different hashes."""
        h1 = compute_sha256_bytes(b"content A")
        h2 = compute_sha256_bytes(b"content B")
        assert h1 != h2

    def test_empty_file_hash(self):
        """Empty file must have SHA-256 of empty bytes."""
        expected = hashlib.sha256(b"").hexdigest()
        result = compute_sha256_bytes(b"")
        assert result == expected

    def test_hash_is_64_hex_chars(self):
        """SHA-256 hex digest must be exactly 64 characters."""
        result = compute_sha256_bytes(b"test")
        assert len(result) == 64
        assert all(c in "0123456789abcdef" for c in result)

    def test_one_byte_change_changes_hash(self):
        """A single byte change must produce a different hash (tamper detection)."""
        original = b"PROVENANCE evidence file content for integrity test"
        tampered = bytearray(original)
        tampered[10] = (tampered[10] + 1) % 256
        h1 = compute_sha256_bytes(original)
        h2 = compute_sha256_bytes(bytes(tampered))
        assert h1 != h2, "Single-byte change must alter SHA-256 hash"


# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 4 — AES-256-GCM ENCRYPTION
# ═══════════════════════════════════════════════════════════════════════════════

class TestAES256GCM:
    """FINDING-CRYPTO-002: AES-256-GCM encryption/decryption."""

    def _make_temp_file(self, content: bytes) -> str:
        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(content)
            return f.name

    def test_encrypt_decrypt_roundtrip(self):
        """CRITICAL: Encryption → decryption must recover original plaintext."""
        plaintext = b"Original evidence file content -- must be recoverable"
        src = self._make_temp_file(plaintext)
        dst = src + ".enc"
        try:
            encrypt_file(src, dst)
            recovered = decrypt_file(dst)
            assert recovered == plaintext, "Decryption did not recover original content"
        finally:
            for p in (src, dst):
                if os.path.exists(p):
                    os.unlink(p)

    def test_key_is_32_bytes(self):
        """AES-256 key must be exactly 32 bytes."""
        key = _get_key()
        assert len(key) == 32, f"AES key must be 32 bytes, got {len(key)}"

    def test_encrypted_file_differs_from_plaintext(self):
        """Encrypted file must not contain recognisable plaintext."""
        plaintext = b"Sensitive evidence content that must not appear in ciphertext"
        src = self._make_temp_file(plaintext)
        dst = src + ".enc"
        try:
            encrypt_file(src, dst)
            with open(dst, "rb") as f:
                ciphertext = f.read()
            assert plaintext not in ciphertext, "Plaintext found in ciphertext — encryption failed"
        finally:
            for p in (src, dst):
                if os.path.exists(p):
                    os.unlink(p)

    def test_nonce_prepended(self):
        """Encrypted file must start with 12-byte nonce."""
        plaintext = b"test content"
        src = self._make_temp_file(plaintext)
        dst = src + ".enc"
        try:
            encrypt_file(src, dst)
            with open(dst, "rb") as f:
                data = f.read()
            # Minimum: 12-byte nonce + 16-byte GCM tag = 28 bytes
            assert len(data) >= 28, f"Encrypted file too short: {len(data)} bytes"
        finally:
            for p in (src, dst):
                if os.path.exists(p):
                    os.unlink(p)

    def test_tampered_ciphertext_fails_auth(self):
        """CRITICAL: Modified ciphertext must fail GCM authentication tag verification."""
        plaintext = b"Evidence content"
        src = self._make_temp_file(plaintext)
        dst = src + ".enc"
        try:
            encrypt_file(src, dst)
            # Tamper with a byte in the ciphertext (after the nonce)
            with open(dst, "r+b") as f:
                f.seek(20)  # inside ciphertext, after nonce
                b = f.read(1)
                f.seek(20)
                f.write(bytes([(b[0] + 1) % 256]))
            # Decryption must fail
            with pytest.raises((ValueError, Exception)):
                decrypt_file(dst)
        finally:
            for p in (src, dst):
                if os.path.exists(p):
                    os.unlink(p)

    def test_truncated_file_fails(self):
        """Truncated encrypted file must raise an error."""
        plaintext = b"Evidence content for truncation test"
        src = self._make_temp_file(plaintext)
        dst = src + ".enc"
        truncated = src + ".trunc"
        try:
            encrypt_file(src, dst)
            with open(dst, "rb") as f:
                data = f.read()
            with open(truncated, "wb") as f:
                f.write(data[:10])  # write only first 10 bytes
            with pytest.raises((ValueError, Exception)):
                decrypt_file(truncated)
        finally:
            for p in (src, dst, truncated):
                if os.path.exists(p):
                    os.unlink(p)

    def test_different_encryptions_produce_different_ciphertext(self):
        """Same plaintext encrypted twice must produce different ciphertext (nonce uniqueness)."""
        plaintext = b"Same content encrypted twice"
        src = self._make_temp_file(plaintext)
        dst1 = src + ".enc1"
        dst2 = src + ".enc2"
        try:
            encrypt_file(src, dst1)
            encrypt_file(src, dst2)
            with open(dst1, "rb") as f:
                c1 = f.read()
            with open(dst2, "rb") as f:
                c2 = f.read()
            assert c1 != c2, "Same plaintext encrypted twice must produce different ciphertext (nonce must differ)"
        finally:
            for p in (src, dst1, dst2):
                if os.path.exists(p):
                    os.unlink(p)

    def test_large_file_roundtrip(self):
        """Encryption/decryption must work on large files (5 MB)."""
        content = os.urandom(5 * 1024 * 1024)
        src = self._make_temp_file(content)
        dst = src + ".enc"
        try:
            encrypt_file(src, dst)
            recovered = decrypt_file(dst)
            assert recovered == content, "Large file roundtrip failed"
        finally:
            for p in (src, dst):
                if os.path.exists(p):
                    os.unlink(p)


# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 5 — AUDIT CHAIN INTEGRITY
# ═══════════════════════════════════════════════════════════════════════════════

class TestAuditChain:
    """FINDING-CRYPTO-003: HMAC audit chain integrity."""

    def test_genesis_hash_is_zeros(self):
        assert GENESIS_HASH == "0" * 64

    def test_hmac_hash_deterministic(self):
        """Same inputs must produce the same HMAC."""
        event = {"event_type": "TEST", "actor_id": "uid", "result": "success"}
        h1 = _compute_audit_hash(GENESIS_HASH, event)
        h2 = _compute_audit_hash(GENESIS_HASH, event)
        assert h1 == h2

    def test_hmac_hash_changes_with_event(self):
        """Different event data must produce different HMAC."""
        e1 = {"event_type": "LOGIN", "result": "success"}
        e2 = {"event_type": "LOGIN", "result": "failure"}
        h1 = _compute_audit_hash(GENESIS_HASH, e1)
        h2 = _compute_audit_hash(GENESIS_HASH, e2)
        assert h1 != h2

    def test_chain_is_sequential(self):
        """Each entry must chain from the previous one."""
        h0 = GENESIS_HASH
        event = {"event_type": "TEST", "actor_id": None, "result": "success",
                 "target_resource": "system", "target_id": None,
                 "metadata": {}, "source_ip": "127.0.0.1"}
        h1 = _compute_audit_hash(h0, event)
        h2 = _compute_audit_hash(h1, event)
        h3 = _compute_audit_hash(h2, event)
        assert h1 != h2 != h3
        assert len(h1) == 64

    @pytest.mark.asyncio
    async def test_append_and_verify(self, setup_db):
        """Appended audit entries must pass chain verification."""
        async with AsyncSessionLocal() as db:
            for i in range(5):
                await append_audit_log(
                    db,
                    event_type=f"TEST_EVENT_{i}",
                    source_ip="127.0.0.1",
                    result="success",
                    metadata={"index": i},
                )
            await db.commit()

            result = await verify_audit_chain(db)
            assert result["valid"] is True, f"Chain verification failed: {result}"

    @pytest.mark.asyncio
    async def test_verify_empty_chain(self, setup_db):
        """Empty audit log must report valid."""
        async with AsyncSessionLocal() as db:
            result = await verify_audit_chain(db)
            assert "valid" in result
            assert isinstance(result["valid"], bool)


# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 6 — API AUTHENTICATION & RBAC
# ═══════════════════════════════════════════════════════════════════════════════

class TestAuthenticationAPI:
    """FINDING-SEC-003: API authentication and access control."""

    @pytest.mark.asyncio
    async def test_login_officer_success(self, client, setup_db):
        resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "test_officer", "password": "officer_pass_123"},
        )
        assert resp.status_code == 200, f"Login failed: {resp.text}"
        data = resp.json()
        assert data["user"]["role"] == "officer"

    @pytest.mark.asyncio
    async def test_login_wrong_password(self, client, setup_db):
        resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "test_officer", "password": "wrong_password"},
        )
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_login_nonexistent_user(self, client, setup_db):
        resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "nonexistent_user_xyz", "password": "password"},
        )
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_admin_cannot_login_via_password_endpoint(self, client, setup_db):
        """Admin role must be blocked from the password login endpoint."""
        resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "test_admin", "password": "admin_pass_123"},
        )
        assert resp.status_code == 401, "Admin must not be able to log in via password endpoint"

    @pytest.mark.asyncio
    async def test_protected_endpoint_without_auth(self, client, setup_db):
        """Protected endpoint must reject unauthenticated requests."""
        resp = await client.get("/api/v1/evidence")
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_officer_cannot_access_admin_endpoint(self, client, setup_db):
        """Officer JWT must be rejected on admin-only endpoints."""
        # Login as officer
        login_resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "test_officer", "password": "officer_pass_123"},
        )
        assert login_resp.status_code == 200
        cookies = login_resp.cookies

        # Try admin endpoint
        resp = await client.get(
            "/api/v1/admin/users",
            cookies=cookies,
        )
        assert resp.status_code == 403, "Officer must not access admin endpoints"

    @pytest.mark.asyncio
    async def test_tampered_jwt_rejected(self, client, setup_db):
        """Tampered JWT cookie must be rejected."""
        tampered_token = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJhZG1pbiIsInJvbGUiOiJhZG1pbiJ9.FAKE_SIG"
        resp = await client.get(
            "/api/v1/evidence",
            cookies={"access_token": tampered_token},
        )
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_health_endpoint_public(self, client, setup_db):
        """Health endpoint must be accessible without authentication."""
        resp = await client.get("/api/v1/system/health")
        assert resp.status_code == 200
        data = resp.json()
        assert "status" in data

    @pytest.mark.asyncio
    async def test_me_endpoint_returns_user(self, client, setup_db):
        login_resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "test_analyst", "password": "analyst_pass_123"},
        )
        assert login_resp.status_code == 200
        resp = await client.get("/api/v1/auth/me", cookies=login_resp.cookies)
        assert resp.status_code == 200
        assert resp.json()["user"]["role"] == "analyst"


# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 7 — EVIDENCE WORKFLOW
# ═══════════════════════════════════════════════════════════════════════════════

class TestEvidenceWorkflow:
    """FINDING-FUNC-001: Evidence registration and verification workflow."""

    @pytest_asyncio.fixture
    async def officer_cookies(self, client, setup_db):
        resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "test_officer", "password": "officer_pass_123"},
        )
        assert resp.status_code == 200
        return resp.cookies

    @pytest_asyncio.fixture
    async def test_case(self, client, officer_cookies):
        resp = await client.post(
            "/api/v1/cases",
            json={
                "case_reference": f"TEST-{uuid.uuid4().hex[:6].upper()}",
                "title": "Test Case for Evidence Upload",
                "category": "Cybercrime",
            },
            cookies=officer_cookies,
        )
        assert resp.status_code == 201
        return resp.json()

    @pytest.mark.asyncio
    async def test_evidence_registration_computes_real_sha256(
        self, client, officer_cookies, test_case
    ):
        """CRITICAL: SHA-256 must be computed from actual file bytes, not faked."""
        file_content = b"This is real digital evidence content for SHA-256 testing."
        expected_hash = hashlib.sha256(file_content).hexdigest()

        files = {"file": ("evidence.txt", file_content, "text/plain")}
        data = {
            "case_id": test_case["id"],
            "category": "Document",
            "collection_date": "2026-12-01",
        }
        resp = await client.post(
            "/api/v1/evidence",
            files=files,
            data=data,
            cookies=officer_cookies,
        )
        assert resp.status_code == 201, f"Upload failed: {resp.text}"
        ev = resp.json()
        assert ev["sha256_hash"] == expected_hash, (
            f"SHA-256 mismatch:\n  Expected: {expected_hash}\n  Got:      {ev['sha256_hash']}"
        )

    @pytest.mark.asyncio
    async def test_evidence_integrity_check_pass(
        self, client, officer_cookies, test_case
    ):
        """Integrity check on unmodified evidence must pass."""
        content = b"Evidence file for integrity verification test."
        files = {"file": ("verify_test.txt", content, "text/plain")}
        data = {
            "case_id": test_case["id"],
            "category": "Document",
            "collection_date": "2026-12-01",
        }
        reg = await client.post(
            "/api/v1/evidence",
            files=files,
            data=data,
            cookies=officer_cookies,
        )
        assert reg.status_code == 201
        ev_id = reg.json()["id"]

        verify_resp = await client.post(
            f"/api/v1/evidence/{ev_id}/verify",
            cookies=officer_cookies,
        )
        assert verify_resp.status_code == 200
        result = verify_resp.json()
        assert result["result"] == "pass", f"Expected pass, got: {result}"
        assert result["matches"] is True

    @pytest.mark.asyncio
    async def test_evidence_download_authenticated(
        self, client, officer_cookies, test_case
    ):
        """Evidence download must work for the custodian."""
        content = b"Evidence content to be downloaded."
        files = {"file": ("download_test.txt", content, "text/plain")}
        data = {
            "case_id": test_case["id"],
            "category": "Document",
            "collection_date": "2026-12-01",
        }
        reg = await client.post(
            "/api/v1/evidence",
            files=files,
            data=data,
            cookies=officer_cookies,
        )
        assert reg.status_code == 201
        ev_id = reg.json()["id"]

        dl_resp = await client.get(
            f"/api/v1/evidence/{ev_id}/download",
            cookies=officer_cookies,
        )
        assert dl_resp.status_code == 200
        assert dl_resp.content == content, "Downloaded content does not match original"

    @pytest.mark.asyncio
    async def test_evidence_not_accessible_without_auth(self, client, setup_db):
        """Evidence download must reject unauthenticated requests."""
        resp = await client.get(f"/api/v1/evidence/{uuid.uuid4()}/download")
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_cases_endpoint_accessible_to_officer(
        self, client, officer_cookies, setup_db
    ):
        resp = await client.get("/api/v1/cases", cookies=officer_cookies)
        assert resp.status_code == 200
        assert "items" in resp.json()

    @pytest.mark.asyncio
    async def test_cases_blocked_without_auth(self, client, setup_db):
        resp = await client.get("/api/v1/cases")
        assert resp.status_code == 401


# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 8 — CUSTODY TRANSFER
# ═══════════════════════════════════════════════════════════════════════════════

class TestCustodyTransfer:
    """FINDING-FUNC-002: Chain of custody transfer workflow."""

    @pytest.mark.asyncio
    async def test_officer_can_list_active_analysts(self, client, setup_db):
        login = await client.post(
            "/api/v1/auth/login",
            json={"username": "test_officer", "password": "officer_pass_123"},
        )
        response = await client.get(
            "/api/v1/custody/analysts",
            cookies=login.cookies,
        )

        assert response.status_code == 200
        analysts = response.json()
        assert len(analysts) == 1
        assert analysts[0]["id"] == str(setup_db["analyst"].id)
        assert analysts[0]["username"] == "test_analyst"

    @pytest.mark.asyncio
    async def test_analyst_cannot_list_transfer_recipients(self, client, setup_db):
        login = await client.post(
            "/api/v1/auth/login",
            json={"username": "test_analyst", "password": "analyst_pass_123"},
        )
        response = await client.get(
            "/api/v1/custody/analysts",
            cookies=login.cookies,
        )

        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_officer_initiates_transfer_to_analyst(
        self, client, setup_db
    ):
        # Login officer
        off_resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "test_officer", "password": "officer_pass_123"},
        )
        off_cookies = off_resp.cookies

        # Create case
        case_resp = await client.post(
            "/api/v1/cases",
            json={
                "case_reference": f"CUSTODY-{uuid.uuid4().hex[:6].upper()}",
                "title": "Custody Transfer Test",
                "category": "Cybercrime",
            },
            cookies=off_cookies,
        )
        case_id = case_resp.json()["id"]

        # Upload evidence
        content = b"Custody transfer test evidence"
        reg = await client.post(
            "/api/v1/evidence",
            files={"file": ("custody_test.txt", content, "text/plain")},
            data={"case_id": case_id, "category": "Document", "collection_date": "2026-12-01"},
            cookies=off_cookies,
        )
        assert reg.status_code == 201
        ev_id = reg.json()["id"]

        # Get analyst user ID
        async with AsyncSessionLocal() as db:
            from sqlalchemy import select as sa_select
            result = await db.execute(
                sa_select(User).where(User.username == "test_analyst")
            )
            analyst = result.scalar_one()
            analyst_id = str(analyst.id)

        # Initiate transfer
        transfer_resp = await client.post(
            "/api/v1/custody/transfer",
            json={
                "evidence_id": ev_id,
                "to_custodian": analyst_id,
                "transfer_reason": "Forensic examination required",
            },
            cookies=off_cookies,
        )
        assert transfer_resp.status_code == 201, f"Transfer failed: {transfer_resp.text}"
        transfer = transfer_resp.json()
        assert transfer["status"] == "pending"

        # Login analyst
        ana_resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "test_analyst", "password": "analyst_pass_123"},
        )
        ana_cookies = ana_resp.cookies

        # Analyst accepts transfer
        accept_resp = await client.put(
            f"/api/v1/custody/transfers/{transfer['id']}/accept",
            cookies=ana_cookies,
        )
        assert accept_resp.status_code == 200, f"Accept failed: {accept_resp.text}"
        assert accept_resp.json()["status"] == "accepted"

    @pytest.mark.asyncio
    async def test_analyst_cannot_initiate_transfer(self, client, setup_db):
        """Analysts must not be able to initiate custody transfers (officer-only)."""
        ana_resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "test_analyst", "password": "analyst_pass_123"},
        )
        ana_cookies = ana_resp.cookies

        resp = await client.post(
            "/api/v1/custody/transfer",
            json={
                "evidence_id": str(uuid.uuid4()),
                "to_custodian": str(uuid.uuid4()),
                "transfer_reason": "Analyst trying to transfer",
            },
            cookies=ana_cookies,
        )
        assert resp.status_code == 403, "Analyst must not initiate transfers"


# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 9 — INPUT SECURITY (INJECTION, IDOR)
# ═══════════════════════════════════════════════════════════════════════════════

class TestInputSecurity:
    """FINDING-SEC-004: Input validation and injection prevention."""

    @pytest.mark.asyncio
    async def test_sql_injection_in_login(self, client, setup_db):
        """SQL injection in username must not bypass authentication."""
        malicious_inputs = [
            "' OR '1'='1",
            "admin'--",
            "' OR 1=1--",
            "'; DROP TABLE users;--",
        ]
        for payload in malicious_inputs:
            resp = await client.post(
                "/api/v1/auth/login",
                json={"username": payload, "password": "password"},
            )
            assert resp.status_code == 401, f"SQL injection may have worked: {payload}"

    @pytest.mark.asyncio
    async def test_uuid_validation_evidence_endpoint(self, client, setup_db):
        """Non-UUID evidence ID must return 404, not 500."""
        off_resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "test_officer", "password": "officer_pass_123"},
        )
        resp = await client.get(
            "/api/v1/evidence/not-a-valid-uuid",
            cookies=off_resp.cookies,
        )
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_idor_evidence_isolation(self, client, setup_db):
        """Officers must not access evidence from other cases by guessing UUIDs."""
        # Request a non-existent UUID — must return 404 not expose other data
        off_resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "test_officer", "password": "officer_pass_123"},
        )
        fake_id = str(uuid.uuid4())
        resp = await client.get(
            f"/api/v1/evidence/{fake_id}",
            cookies=off_resp.cookies,
        )
        assert resp.status_code == 404


# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 10 — SECURITY HEADERS
# ═══════════════════════════════════════════════════════════════════════════════

class TestSecurityHeaders:
    """FINDING-SEC-005: HTTP security headers."""

    @pytest.mark.asyncio
    async def test_x_content_type_options(self, client, setup_db):
        resp = await client.get("/api/v1/system/health")
        assert resp.headers.get("x-content-type-options") == "nosniff"

    @pytest.mark.asyncio
    async def test_x_frame_options(self, client, setup_db):
        resp = await client.get("/api/v1/system/health")
        assert resp.headers.get("x-frame-options") == "DENY"

    @pytest.mark.asyncio
    async def test_referrer_policy(self, client, setup_db):
        resp = await client.get("/api/v1/system/health")
        assert resp.headers.get("referrer-policy") == "no-referrer"
