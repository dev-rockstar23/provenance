"""
PROVENANCE API Integration Tests
Tests all major workflows end-to-end against the real FastAPI app.
"""
import asyncio
import hashlib
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from httpx import AsyncClient, ASGITransport

from app.main import app
from app.db import engine, Base, AsyncSessionLocal
from app.models.user import User
from app.security.passwords import hash_password
from app.security.jwt import create_access_token

passed = failed = 0
failures = []


def p(name): 
    global passed
    print(f"  PASS  {name}")
    passed += 1


def f(name, err):
    global failed
    print(f"  FAIL  {name}\n        {err}")
    failed += 1
    failures.append((name, str(err)[:200]))


async def atest(name, coro):
    try:
        await coro
        p(name)
    except Exception as e:
        f(name, e)


async def main():
    print("\n" + "="*68)
    print("  PROVENANCE API Integration Tests")
    print("="*68)

    # ── Setup ────────────────────────────────────────────────────────────────
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        users = [
            User(username="int_officer", email="int_officer@test.com", role="officer",
                 password_hash=hash_password("officer123!"), is_active=True),
            User(username="int_analyst", email="int_analyst@test.com", role="analyst",
                 password_hash=hash_password("analyst123!"), is_active=True),
            User(username="int_admin", email="int_admin@test.com", role="admin",
                 mobile_number="8888888888", password_hash=hash_password("admin123!"), is_active=True),
            User(username="inactive_user", email="inactive@test.com", role="officer",
                 password_hash=hash_password("pass123"), is_active=False),
        ]
        db.add_all(users)
        await db.commit()
        for u in users:
            await db.refresh(u)
        officer_id = str(users[0].id)
        analyst_id = str(users[1].id)
        admin_id = str(users[2].id)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:

        print("\n[1] Authentication")

        # Health is public
        await atest("Health endpoint accessible without auth",
            assert_eq((await c.get("/api/v1/system/health")).status_code, 200))

        # Protected endpoints require auth
        await atest("Evidence list blocked without auth",
            assert_eq((await c.get("/api/v1/evidence")).status_code, 401))
        await atest("Cases blocked without auth",
            assert_eq((await c.get("/api/v1/cases")).status_code, 401))
        await atest("Admin users blocked without auth",
            assert_eq((await c.get("/api/v1/admin/users")).status_code, 401))

        # Officer login
        lr = await c.post("/api/v1/auth/login",
            json={"username": "int_officer", "password": "officer123!"})
        await atest("Officer login succeeds",
            assert_eq(lr.status_code, 200))
        await atest("Officer login returns correct role",
            assert_eq(lr.json()["user"]["role"], "officer"))
        off_cookies = lr.cookies

        # Analyst login
        alr = await c.post("/api/v1/auth/login",
            json={"username": "int_analyst", "password": "analyst123!"})
        await atest("Analyst login succeeds", assert_eq(alr.status_code, 200))
        ana_cookies = alr.cookies

        # Wrong password
        await atest("Wrong password returns 401",
            assert_eq((await c.post("/api/v1/auth/login",
                json={"username": "int_officer", "password": "WRONG"})).status_code, 401))

        # Admin blocked from password endpoint
        await atest("Admin blocked from password login endpoint",
            assert_eq((await c.post("/api/v1/auth/login",
                json={"username": "int_admin", "password": "admin123!"})).status_code, 401))

        # Inactive user blocked
        await atest("Inactive account cannot login",
            assert_in((await c.post("/api/v1/auth/login",
                json={"username": "inactive_user", "password": "pass123"})).status_code, (401, 403)))

        # Tampered JWT
        await atest("Tampered JWT returns 401",
            assert_eq((await c.get("/api/v1/evidence",
                cookies={"access_token": "eyJ.eyJ.FAKE"})).status_code, 401))

        # /me endpoint
        me_r = await c.get("/api/v1/auth/me", cookies=off_cookies)
        await atest("/auth/me returns current user", assert_eq(me_r.status_code, 200))

        print("\n[2] RBAC Enforcement")

        # Officer cannot access admin endpoints
        await atest("Officer blocked from /admin/users",
            assert_eq((await c.get("/api/v1/admin/users", cookies=off_cookies)).status_code, 403))
        await atest("Officer blocked from /admin/keys",
            assert_eq((await c.get("/api/v1/admin/keys", cookies=off_cookies)).status_code, 403))
        await atest("Analyst blocked from /admin/users",
            assert_eq((await c.get("/api/v1/admin/users", cookies=ana_cookies)).status_code, 403))

        # Admin using JWT directly (bypass OTP for integration testing)
        admin_token = create_access_token(admin_id, "admin")
        adm_cookies = {"access_token": admin_token}
        await atest("Admin can access /admin/users",
            assert_eq((await c.get("/api/v1/admin/users", cookies=adm_cookies)).status_code, 200))

        print("\n[3] Cases")

        case_ref = f"INT-{uuid.uuid4().hex[:6].upper()}"
        cr = await c.post("/api/v1/cases",
            json={"case_reference": case_ref, "title": "Integration Test Case", "category": "Cybercrime"},
            cookies=off_cookies)
        await atest("Officer creates case", assert_eq(cr.status_code, 201))
        await atest("Case reference correct", assert_eq(cr.json().get("case_reference"), case_ref))
        case_id = cr.json().get("id")

        # Duplicate case reference blocked
        await atest("Duplicate case reference rejected",
            assert_eq((await c.post("/api/v1/cases",
                json={"case_reference": case_ref, "title": "Dup", "category": "Fraud"},
                cookies=off_cookies)).status_code, 409))

        await atest("Cases list accessible to officer",
            assert_eq((await c.get("/api/v1/cases", cookies=off_cookies)).status_code, 200))
        await atest("Cases list blocked without auth",
            assert_eq((await c.get("/api/v1/cases")).status_code, 401))

        print("\n[4] Evidence Registration & SHA-256")

        # Upload evidence and verify SHA-256 is correct
        file_content = b"Digital evidence file for SHA-256 integrity verification test 123456"
        expected_hash = hashlib.sha256(file_content).hexdigest()
        reg_r = await c.post("/api/v1/evidence",
            files={"file": ("evidence.txt", file_content, "text/plain")},
            data={"case_id": case_id, "category": "Document", "collection_date": "2026-12-01"},
            cookies=off_cookies)
        await atest("Evidence registration succeeds", assert_eq(reg_r.status_code, 201))

        got_hash = reg_r.json().get("sha256_hash", "MISSING") if reg_r.status_code == 201 else "UPLOAD_FAILED"
        await atest(f"SHA-256 matches local computation ({expected_hash[:16]}...)",
            assert_eq(got_hash, expected_hash))

        ev_id = reg_r.json().get("id") if reg_r.status_code == 201 else None

        if ev_id:
            # Verify integrity
            vr = await c.post(f"/api/v1/evidence/{ev_id}/verify", cookies=off_cookies)
            await atest("Integrity check passes on fresh evidence", assert_eq(vr.status_code, 200))
            await atest("Integrity result is 'pass'",
                assert_eq(vr.json().get("result"), "pass"))
            await atest("matches=True",
                assert_eq(vr.json().get("matches"), True))

            # Download returns exact original bytes
            dl_r = await c.get(f"/api/v1/evidence/{ev_id}/download", cookies=off_cookies)
            await atest("Evidence download returns 200", assert_eq(dl_r.status_code, 200))
            await atest("Downloaded content matches original bytes",
                assert_eq(dl_r.content, file_content))

            # Download blocked without auth
            await atest("Evidence download blocked without auth",
                assert_eq((await c.get(f"/api/v1/evidence/{ev_id}/download")).status_code, 401))

        # Disallowed extension blocked
        await atest("PHP file upload blocked",
            assert_eq((await c.post("/api/v1/evidence",
                files={"file": ("shell.php", b"<?php ?>", "application/x-php")},
                data={"case_id": case_id, "category": "Document", "collection_date": "2026-12-01"},
                cookies=off_cookies)).status_code, 415))

        print("\n[5] Custody Transfer")

        if ev_id:
            # Officer initiates transfer
            tr = await c.post("/api/v1/custody/transfer",
                json={"evidence_id": ev_id, "to_custodian": analyst_id,
                      "transfer_reason": "Forensic examination"},
                cookies=off_cookies)
            await atest("Officer initiates transfer", assert_eq(tr.status_code, 201))
            await atest("Transfer status is pending",
                assert_eq(tr.json().get("status"), "pending"))
            transfer_id = tr.json().get("id")

            # Analyst sees incoming transfer
            inc_r = await c.get("/api/v1/custody/transfers/incoming", cookies=ana_cookies)
            await atest("Analyst sees incoming transfer", assert_eq(inc_r.status_code, 200))

            # Analyst accepts
            if transfer_id:
                acc_r = await c.put(f"/api/v1/custody/transfers/{transfer_id}/accept",
                    cookies=ana_cookies)
                await atest("Analyst accepts transfer", assert_eq(acc_r.status_code, 200))
                await atest("Transfer status is accepted",
                    assert_eq(acc_r.json().get("status"), "accepted"))

            # Analyst cannot initiate transfers (officer-only)
            await atest("Analyst cannot initiate transfer (RBAC)",
                assert_eq((await c.post("/api/v1/custody/transfer",
                    json={"evidence_id": str(uuid.uuid4()), "to_custodian": analyst_id,
                          "transfer_reason": "Analyst trying"},
                    cookies=ana_cookies)).status_code, 403))

        print("\n[6] Input Security")

        # SQL injection attempts
        for sql in ["' OR '1'='1", "admin'--", "'; DROP TABLE users;--"]:
            r = await c.post("/api/v1/auth/login", json={"username": sql, "password": "x"})
            if r.status_code != 401:
                f(f"SQL injection not blocked: {sql}", f"Got {r.status_code}")
            else:
                p(f"SQL injection blocked: {sql[:20]}")

        # Invalid UUID → 404
        await atest("Invalid UUID returns 404",
            assert_eq((await c.get("/api/v1/evidence/not-a-uuid", cookies=off_cookies)).status_code, 404))
        await atest("Random UUID returns 404",
            assert_eq((await c.get(f"/api/v1/evidence/{uuid.uuid4()}", cookies=off_cookies)).status_code, 404))

        print("\n[7] Security Headers")
        health_r = await c.get("/api/v1/system/health")
        await atest("X-Content-Type-Options: nosniff",
            assert_eq(health_r.headers.get("x-content-type-options"), "nosniff"))
        await atest("X-Frame-Options: DENY",
            assert_eq(health_r.headers.get("x-frame-options"), "DENY"))
        await atest("Referrer-Policy: no-referrer",
            assert_eq(health_r.headers.get("referrer-policy"), "no-referrer"))

        print("\n[8] Audit Trail")
        audit_r = await c.get("/api/v1/audit/logs", cookies=adm_cookies)
        await atest("Admin can read audit logs", assert_eq(audit_r.status_code, 200))

        verify_r = await c.post("/api/v1/audit/verify-chain", cookies=adm_cookies)
        await atest("Audit chain verification returns 200", assert_eq(verify_r.status_code, 200))
        await atest("Audit chain is valid",
            assert_eq(verify_r.json().get("valid"), True))

        print("\n[9] Logout")
        logout_r = await c.post("/api/v1/auth/logout", cookies=off_cookies)
        await atest("Logout returns 200", assert_eq(logout_r.status_code, 200))

    # Cleanup
    await engine.dispose()
    for f_path in ("./test_provenance.db",):
        if os.path.exists(f_path):
            os.unlink(f_path)
    import shutil
    if os.path.exists("./test_secure_storage"):
        shutil.rmtree("./test_secure_storage")

    # Results
    total = passed + failed
    print("\n" + "="*68)
    print(f"  Tests run:    {total}")
    print(f"  Passed:       {passed}")
    print(f"  Failed:       {failed}")
    if failures:
        print("\n  FAILURES:")
        for name, err in failures:
            print(f"    FAIL: {name}")
            print(f"          {err}")
    if failed == 0:
        print(f"\n  ALL {passed} INTEGRATION TESTS PASSED")
    print("="*68 + "\n")
    return failed


def assert_eq(actual, expected):
    assert actual == expected, f"Expected {expected!r}, got {actual!r}"


def assert_in(actual, container):
    assert actual in container, f"Expected {actual!r} in {container!r}"


if __name__ == "__main__":
    result = asyncio.run(main())
    sys.exit(0 if result == 0 else 1)
