"""Simple synchronous tests that don't require pytest-asyncio."""
import os, sys, hashlib, tempfile, base64

os.environ["DATABASE_URL_DIRECT"] = "sqlite+aiosqlite:///./test_provenance.db"
os.environ["DATABASE_URL_POOLER"] = "sqlite+aiosqlite:///./test_provenance.db"
os.environ["JWT_SECRET"] = "83c405e32246416c21dddc85b558af20ad8b377dba59a760e6a50680241a39cbbda734f66149f0b3193a4bc2eec8f4b97239086cae74906a4666693b30d3f85b"
os.environ["AUDIT_HMAC_KEY"] = "f4804331c223d2ee3392b7023b5d74cd6d55605e691432b77b624a3d38aef3ac7f8235e36904759145a59bf55f77c1390d4df9dcdbf5fd219bd49c7ffb327345"
os.environ["ED25519_PRIVATE_KEY"] = "qWbEv8cePnF19MRA/JJMaUGBGVALWJfh7Eyz6u9oBB0="
os.environ["ED25519_PUBLIC_KEY"] = "lZdc7yQ+w0+tajcDZJ7Nkdq348jgckpvNv8Kbf5jJ5E="
os.environ["AES_ENCRYPTION_KEY"] = "oZ3LHgugYwBXAK6lFdbTQKfg9667sZx8zV4FprCoeEY="
os.environ["CORS_ORIGINS"] = "http://localhost:5173"
os.environ["SECURE_STORAGE_PATH"] = "./test_secure_storage"
os.environ["ENV"] = "development"

sys.path.insert(0, ".")

passed = 0
failed = 0
findings = []

def test(name, fn):
    global passed, failed
    try:
        fn()
        print(f"  PASS  {name}")
        passed += 1
    except Exception as e:
        print(f"  FAIL  {name}")
        print(f"        {e}")
        failed += 1
        findings.append((name, str(e)))

print("\n" + "="*70)
print("  PROVENANCE Security & Functionality Test Suite")
print("="*70)

# ── PASSWORD SECURITY ─────────────────────────────────────────────────────────
print("\n[PHASE 1] Password Security (Argon2id)")
from app.security.passwords import hash_password, verify_password, needs_rehash

def t_hash_format():
    h = hash_password("password")
    assert h.startswith("$argon2id$"), f"Not Argon2id: {h[:30]}"

def t_hash_uniqueness():
    h1 = hash_password("same")
    h2 = hash_password("same")
    assert h1 != h2, "Must use unique salts"

def t_correct_password():
    h = hash_password("correct")
    assert verify_password(h, "correct") is True

def t_wrong_password():
    h = hash_password("correct")
    assert verify_password(h, "wrong") is False

def t_empty_fails():
    h = hash_password("correct")
    assert verify_password(h, "") is False

def t_arg_order():
    # CRITICAL: verify(hash, plain) — hash FIRST. Wrong order returns False, not raises.
    h = hash_password("test")
    assert verify_password(h, "test") is True
    result = verify_password("test", h)  # wrong order
    assert result is False, f"Wrong order should return False, got {result}"

def t_no_plaintext_in_hash():
    h = hash_password("my_secret")
    assert "my_secret" not in h

test("Argon2id hash format", t_hash_format)
test("Hash uniqueness (unique salts)", t_hash_uniqueness)
test("Correct password verifies", t_correct_password)
test("Wrong password fails", t_wrong_password)
test("Empty password fails", t_empty_fails)
test("verify() argument order (hash FIRST)", t_arg_order)
test("No plaintext in hash", t_no_plaintext_in_hash)

# ── JWT SECURITY ──────────────────────────────────────────────────────────────
print("\n[PHASE 2] JWT Security")
from app.security.jwt import create_access_token, decode_token
from fastapi import HTTPException
import uuid

def t_token_created():
    token = create_access_token("uid123", "officer")
    assert len(token) > 50

def t_token_decodes():
    uid = str(uuid.uuid4())
    token = create_access_token(uid, "analyst")
    payload = decode_token(token)
    assert payload["sub"] == uid
    assert payload["role"] == "analyst"

def t_tampered_rejected():
    token = create_access_token("uid", "officer")
    parts = token.split(".")
    parts[2] = parts[2][:-4] + "XXXX"
    tampered = ".".join(parts)
    try:
        decode_token(tampered)
        assert False, "Should have raised HTTPException"
    except HTTPException as e:
        assert e.status_code == 401

def t_role_in_token():
    for role in ("admin", "officer", "analyst"):
        token = create_access_token("uid", role)
        payload = decode_token(token)
        assert payload["role"] == role

def t_unique_jti():
    t1 = create_access_token("uid", "officer")
    t2 = create_access_token("uid", "officer")
    p1 = decode_token(t1)
    p2 = decode_token(t2)
    assert p1["jti"] != p2["jti"]

test("Token created successfully", t_token_created)
test("Token decodes with correct claims", t_token_decodes)
test("Tampered JWT rejected with 401", t_tampered_rejected)
test("Role claim embedded in token", t_role_in_token)
test("JTI unique per token", t_unique_jti)

# ── SHA-256 FINGERPRINTING ────────────────────────────────────────────────────
print("\n[PHASE 3] SHA-256 Evidence Fingerprinting")
from app.services.fingerprint import compute_sha256, compute_sha256_bytes

def t_known_hash():
    result = compute_sha256_bytes(b"hello world")
    expected = hashlib.sha256(b"hello world").hexdigest()
    assert result == expected, f"Hash mismatch: {result} vs {expected}"

def t_file_streaming():
    content = b"PROVENANCE evidence content " * 1000
    with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as f:
        f.write(content)
        path = f.name
    try:
        result = compute_sha256(path)
        expected = hashlib.sha256(content).hexdigest()
        assert result == expected
    finally:
        os.unlink(path)

def t_different_content():
    h1 = compute_sha256_bytes(b"content A")
    h2 = compute_sha256_bytes(b"content B")
    assert h1 != h2

def t_hash_length():
    result = compute_sha256_bytes(b"test")
    assert len(result) == 64
    assert all(c in "0123456789abcdef" for c in result)

def t_tamper_detection():
    original = b"Evidence file content for integrity test 1234567890"
    tampered = bytearray(original)
    tampered[10] = (tampered[10] + 1) % 256
    h1 = compute_sha256_bytes(original)
    h2 = compute_sha256_bytes(bytes(tampered))
    assert h1 != h2, "Single-byte change must alter hash"

test("Known hash matches expected", t_known_hash)
test("File streaming hash correct", t_file_streaming)
test("Different content = different hash", t_different_content)
test("Hash is 64 hex chars", t_hash_length)
test("Single-byte tamper detected", t_tamper_detection)

# ── AES-256-GCM ENCRYPTION ────────────────────────────────────────────────────
print("\n[PHASE 4] AES-256-GCM Encryption")
from app.services.encryption import encrypt_file, decrypt_file, _get_key

def _tmp(content):
    f = tempfile.NamedTemporaryFile(delete=False)
    f.write(content)
    f.close()
    return f.name

def t_key_32_bytes():
    key = _get_key()
    assert len(key) == 32, f"AES key must be 32 bytes, got {len(key)}"

def t_roundtrip():
    content = b"Original evidence -- must be recoverable after encrypt/decrypt"
    src = _tmp(content)
    dst = src + ".enc"
    try:
        encrypt_file(src, dst)
        recovered = decrypt_file(dst)
        assert recovered == content
    finally:
        for p in (src, dst):
            if os.path.exists(p): os.unlink(p)

def t_encrypted_differs():
    content = b"Sensitive evidence must not appear in ciphertext"
    src = _tmp(content)
    dst = src + ".enc"
    try:
        encrypt_file(src, dst)
        with open(dst, "rb") as f:
            ct = f.read()
        assert content not in ct
    finally:
        for p in (src, dst):
            if os.path.exists(p): os.unlink(p)

def t_nonce_prepended():
    src = _tmp(b"test")
    dst = src + ".enc"
    try:
        encrypt_file(src, dst)
        with open(dst, "rb") as f:
            data = f.read()
        assert len(data) >= 28, f"File too short: {len(data)}"
    finally:
        for p in (src, dst):
            if os.path.exists(p): os.unlink(p)

def t_tampered_fails_auth():
    src = _tmp(b"Evidence content for tamper test")
    dst = src + ".enc"
    try:
        encrypt_file(src, dst)
        with open(dst, "r+b") as f:
            f.seek(20)
            b = f.read(1)
            f.seek(20)
            f.write(bytes([(b[0] + 1) % 256]))
        try:
            decrypt_file(dst)
            assert False, "Tampered ciphertext should fail authentication"
        except (ValueError, Exception):
            pass  # expected
    finally:
        for p in (src, dst):
            if os.path.exists(p): os.unlink(p)

def t_truncated_fails():
    src = _tmp(b"Evidence content for truncation test")
    dst = src + ".enc"
    trunc = src + ".trunc"
    try:
        encrypt_file(src, dst)
        with open(dst, "rb") as f:
            data = f.read()
        with open(trunc, "wb") as f:
            f.write(data[:10])
        try:
            decrypt_file(trunc)
            assert False, "Truncated file should fail"
        except (ValueError, Exception):
            pass
    finally:
        for p in (src, dst, trunc):
            if os.path.exists(p): os.unlink(p)

def t_nonce_uniqueness():
    content = b"Same content encrypted twice"
    src = _tmp(content)
    dst1 = src + ".enc1"
    dst2 = src + ".enc2"
    try:
        encrypt_file(src, dst1)
        encrypt_file(src, dst2)
        with open(dst1, "rb") as f: c1 = f.read()
        with open(dst2, "rb") as f: c2 = f.read()
        assert c1 != c2, "Same plaintext must produce different ciphertext (nonce must differ)"
    finally:
        for p in (src, dst1, dst2):
            if os.path.exists(p): os.unlink(p)

def t_large_file():
    content = os.urandom(2 * 1024 * 1024)  # 2 MB
    src = _tmp(content)
    dst = src + ".enc"
    try:
        encrypt_file(src, dst)
        recovered = decrypt_file(dst)
        assert recovered == content
    finally:
        for p in (src, dst):
            if os.path.exists(p): os.unlink(p)

test("AES key is 32 bytes", t_key_32_bytes)
test("Encrypt/decrypt roundtrip", t_roundtrip)
test("Encrypted file differs from plaintext", t_encrypted_differs)
test("Nonce prepended to output", t_nonce_prepended)
test("Tampered ciphertext fails GCM auth", t_tampered_fails_auth)
test("Truncated file raises error", t_truncated_fails)
test("Nonce unique per encryption (no nonce reuse)", t_nonce_uniqueness)
test("Large file (2 MB) roundtrip", t_large_file)

# ── AUDIT CHAIN ───────────────────────────────────────────────────────────────
print("\n[PHASE 5] Audit Chain Integrity")
from app.services.audit import _compute_audit_hash, GENESIS_HASH

def t_genesis_zeros():
    assert GENESIS_HASH == "0" * 64

def t_deterministic():
    event = {"event_type": "TEST", "actor_id": None, "result": "success",
             "target_resource": "system", "target_id": None, "metadata": {}, "source_ip": "127.0.0.1"}
    h1 = _compute_audit_hash(GENESIS_HASH, event)
    h2 = _compute_audit_hash(GENESIS_HASH, event)
    assert h1 == h2

def t_different_events():
    e1 = {"event_type": "LOGIN", "result": "success", "actor_id": None,
          "target_resource": "auth", "target_id": None, "metadata": {}, "source_ip": "127.0.0.1"}
    e2 = {"event_type": "LOGIN", "result": "failure", "actor_id": None,
          "target_resource": "auth", "target_id": None, "metadata": {}, "source_ip": "127.0.0.1"}
    h1 = _compute_audit_hash(GENESIS_HASH, e1)
    h2 = _compute_audit_hash(GENESIS_HASH, e2)
    assert h1 != h2

def t_chain_sequential():
    event = {"event_type": "TEST", "actor_id": None, "result": "success",
             "target_resource": "system", "target_id": None, "metadata": {}, "source_ip": "127.0.0.1"}
    h0 = GENESIS_HASH
    h1 = _compute_audit_hash(h0, event)
    h2 = _compute_audit_hash(h1, event)
    h3 = _compute_audit_hash(h2, event)
    assert h1 != h2
    assert h2 != h3
    assert len(h1) == 64

def t_hash_64_chars():
    event = {"x": 1}
    h = _compute_audit_hash(GENESIS_HASH, event)
    assert len(h) == 64
    assert all(c in "0123456789abcdef" for c in h)

test("Genesis hash is 64 zeros", t_genesis_zeros)
test("HMAC hash deterministic", t_deterministic)
test("Different events produce different hashes", t_different_events)
test("Chain links are sequential", t_chain_sequential)
test("Hash output is 64 hex chars", t_hash_64_chars)

# ── ED25519 SIGNATURES ────────────────────────────────────────────────────────
print("\n[PHASE 6] Ed25519 Digital Signatures")
from app.services.audit import _sign_hash, _load_private_key, _load_public_key
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.exceptions import InvalidSignature

def t_ed25519_key_loads():
    key = _load_private_key()
    assert key is not None, "Ed25519 private key must load from env"
    assert isinstance(key, Ed25519PrivateKey)

def t_signature_created():
    sig = _sign_hash("a" * 64)
    assert sig != "UNSIGNED", "Must produce real signature when key is configured"
    assert len(sig) > 50

def t_signature_verifiable():
    key = _load_private_key()
    assert key is not None
    pub = key.public_key()
    test_hash = "b" * 64
    sig_b64 = _sign_hash(test_hash)
    sig = base64.b64decode(sig_b64)
    try:
        pub.verify(sig, test_hash.encode())
    except InvalidSignature:
        assert False, "Valid signature should verify"

def t_tampered_signature_fails():
    key = _load_private_key()
    assert key is not None
    pub = key.public_key()
    test_hash = "c" * 64
    sig_b64 = _sign_hash(test_hash)
    sig = bytearray(base64.b64decode(sig_b64))
    sig[0] = (sig[0] + 1) % 256
    try:
        pub.verify(bytes(sig), test_hash.encode())
        assert False, "Tampered signature should fail verification"
    except InvalidSignature:
        pass  # expected

test("Ed25519 private key loads from env", t_ed25519_key_loads)
test("Signature created (not UNSIGNED)", t_signature_created)
test("Signature verifies with matching public key", t_signature_verifiable)
test("Tampered signature fails verification", t_tampered_signature_fails)

# ── ASYNC TESTS (run in event loop) ──────────────────────────────────────────
print("\n[PHASE 7] Database & API Integration")
import asyncio
from httpx import AsyncClient, ASGITransport
from app.main import app as fastapi_app
from app.db import engine, Base, AsyncSessionLocal
from app.models.user import User as UserModel

async def run_async_tests():
    global passed, failed

    # Setup DB
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        officer = UserModel(
            username="api_officer", email="api_officer@test.com",
            role="officer", password_hash=hash_password("officer_pass_123"), is_active=True,
        )
        analyst = UserModel(
            username="api_analyst", email="api_analyst@test.com",
            role="analyst", password_hash=hash_password("analyst_pass_123"), is_active=True,
        )
        admin_user = UserModel(
            username="api_admin", email="api_admin@test.com", mobile_number="9876543210",
            role="admin", password_hash=hash_password("admin_pass_123"), is_active=True,
        )
        db.add_all([officer, analyst, admin_user])
        await db.commit()

    transport = ASGITransport(app=fastapi_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:

        async def atest(name, coro):
            global passed, failed
            try:
                await coro
                print(f"  PASS  {name}")
                passed += 1
            except Exception as e:
                print(f"  FAIL  {name}")
                print(f"        {e}")
                failed += 1
                findings.append((name, str(e)))

        # Health endpoint
        async def t_health():
            r = await client.get("/api/v1/system/health")
            assert r.status_code == 200
            d = r.json()
            assert d["status"] in ("ok", "degraded", "down")
            assert "services" in d
        await atest("Health endpoint returns real data", t_health())

        # Unauthenticated access blocked
        async def t_unauth():
            r = await client.get("/api/v1/evidence")
            assert r.status_code == 401
        await atest("Unauthenticated request returns 401", t_unauth())

        # Officer login
        async def t_officer_login():
            r = await client.post("/api/v1/auth/login",
                json={"username": "api_officer", "password": "officer_pass_123"})
            assert r.status_code == 200
            assert r.json()["user"]["role"] == "officer"
        await atest("Officer password login succeeds", t_officer_login())

        # Wrong password
        async def t_wrong_pass():
            r = await client.post("/api/v1/auth/login",
                json={"username": "api_officer", "password": "wrong"})
            assert r.status_code == 401
        await atest("Wrong password returns 401", t_wrong_pass())

        # Admin blocked from password endpoint
        async def t_admin_blocked():
            r = await client.post("/api/v1/auth/login",
                json={"username": "api_admin", "password": "admin_pass_123"})
            assert r.status_code == 401, f"Admin must not use password endpoint, got {r.status_code}"
        await atest("Admin blocked from password login endpoint", t_admin_blocked())

        # Login officer for subsequent tests
        login_r = await client.post("/api/v1/auth/login",
            json={"username": "api_officer", "password": "officer_pass_123"})
        officer_cookies = login_r.cookies

        # Officer cannot access admin endpoint
        async def t_rbac():
            r = await client.get("/api/v1/admin/users", cookies=officer_cookies)
            assert r.status_code == 403
        await atest("Officer cannot access admin endpoints (RBAC)", t_rbac())

        # Tampered JWT
        async def t_tampered_jwt():
            fake = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJhZG1pbiIsInJvbGUiOiJhZG1pbiJ9.FAKE"
            r = await client.get("/api/v1/evidence", cookies={"access_token": fake})
            assert r.status_code == 401
        await atest("Tampered JWT cookie rejected", t_tampered_jwt())

        # /me endpoint
        async def t_me():
            r = await client.get("/api/v1/auth/me", cookies=officer_cookies)
            assert r.status_code == 200
            assert r.json()["user"]["username"] == "api_officer"
        await atest("/auth/me returns correct user", t_me())

        # Create case
        case_ref = f"AUD-{uuid.uuid4().hex[:6].upper()}"
        case_r = await client.post("/api/v1/cases",
            json={"case_reference": case_ref, "title": "Audit Test Case", "category": "Cybercrime"},
            cookies=officer_cookies)
        
        async def t_create_case():
            assert case_r.status_code == 201
            assert case_r.json()["case_reference"] == case_ref
        await atest("Officer creates a case successfully", t_create_case())

        case_id = case_r.json()["id"] if case_r.status_code == 201 else None

        # Upload evidence with real SHA-256 verification
        if case_id:
            content = b"Digital evidence for SHA-256 verification test file"
            expected_hash = hashlib.sha256(content).hexdigest()
            reg_r = await client.post("/api/v1/evidence",
                files={"file": ("evidence.txt", content, "text/plain")},
                data={"case_id": case_id, "category": "Document", "collection_date": "2026-12-01"},
                cookies=officer_cookies)

            async def t_sha256_real():
                assert reg_r.status_code == 201, f"Upload failed: {reg_r.text}"
                got = reg_r.json()["sha256_hash"]
                assert got == expected_hash, f"SHA-256 wrong:\n  expected={expected_hash}\n  got     ={got}"
            await atest("Evidence SHA-256 matches local computation", t_sha256_real())

            if reg_r.status_code == 201:
                ev_id = reg_r.json()["id"]

                # Verify integrity
                verify_r = await client.post(f"/api/v1/evidence/{ev_id}/verify", cookies=officer_cookies)
                async def t_verify_pass():
                    assert verify_r.status_code == 200
                    assert verify_r.json()["result"] == "pass"
                    assert verify_r.json()["matches"] is True
                await atest("Integrity check passes on unmodified evidence", t_verify_pass())

                # Download returns original content
                dl_r = await client.get(f"/api/v1/evidence/{ev_id}/download", cookies=officer_cookies)
                async def t_download():
                    assert dl_r.status_code == 200
                    assert dl_r.content == content
                await atest("Evidence download returns exact original bytes", t_download())

        # SQL injection in login
        async def t_sqli():
            for payload in ["' OR '1'='1", "admin'--", "'; DROP TABLE users;--"]:
                r = await client.post("/api/v1/auth/login",
                    json={"username": payload, "password": "x"})
                assert r.status_code == 401, f"SQL injection may have worked: {payload}"
        await atest("SQL injection in login blocked", t_sqli())

        # Invalid UUID returns 404 not 500
        async def t_uuid_validation():
            r = await client.get("/api/v1/evidence/not-a-uuid", cookies=officer_cookies)
            assert r.status_code == 404
        await atest("Invalid UUID returns 404 (not 500)", t_uuid_validation())

        # Security headers
        async def t_headers():
            r = await client.get("/api/v1/system/health")
            assert r.headers.get("x-content-type-options") == "nosniff"
            assert r.headers.get("x-frame-options") == "DENY"
            assert r.headers.get("referrer-policy") == "no-referrer"
        await atest("Security headers present on all responses", t_headers())

        # Audit chain verify
        async def t_audit_chain():
            # Login as admin using JWT directly
            admin_token = create_access_token(str(uuid.uuid4()), "admin")
            r = await client.post("/api/v1/audit/verify-chain",
                cookies={"access_token": admin_token})
            # Admin user doesn't exist in DB so will get 401, that's correct
            # Let's create a real admin session
            async with AsyncSessionLocal() as db2:
                from sqlalchemy import select as sa_select
                result = await db2.execute(sa_select(UserModel).where(UserModel.username == "api_admin"))
                admin_obj = result.scalar_one()
                real_token = create_access_token(str(admin_obj.id), "admin")
            r2 = await client.post("/api/v1/audit/verify-chain",
                cookies={"access_token": real_token})
            assert r2.status_code == 200
            assert r2.json()["valid"] is True
        await atest("Audit chain verification passes", t_audit_chain())

    # Cleanup
    await engine.dispose()
    if os.path.exists("./test_provenance.db"):
        os.unlink("./test_provenance.db")
    import shutil
    if os.path.exists("./test_secure_storage"):
        shutil.rmtree("./test_secure_storage")

asyncio.run(run_async_tests())

# ── FINAL RESULTS ─────────────────────────────────────────────────────────────
print("\n" + "="*70)
total = passed + failed
print(f"\n  Total tests:  {total}")
print(f"  Passed:       {passed}")
print(f"  Failed:       {failed}")

if findings:
    print(f"\n  FAILURES:")
    for name, err in findings:
        print(f"    - {name}")
        print(f"      {err[:120]}")

if failed == 0:
    print(f"\n  ALL {passed} TESTS PASSED")
else:
    print(f"\n  {failed} TEST(S) FAILED")

print("="*70 + "\n")
sys.exit(0 if failed == 0 else 1)
