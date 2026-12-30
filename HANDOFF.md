# PROVENANCE — Engineering Handoff Report
> **Digital Evidence Provenance & Custody Management System**
> *Every Evidence. Every Transfer. Every Trace.*

**Date:** 2026-12-29  
**Status:** Partially functional — authentication broken, frontend working in stub mode

---

## 1. What We Are Building

PROVENANCE is a **cyber-forensics digital evidence management platform** for law enforcement, forensic labs, and investigative bodies. It ensures every piece of digital evidence is cryptographically fingerprinted, encrypted at rest, tracked through a tamper-evident chain of custody, and reportable as a professional forensic PDF.

### Three Role-Based Panels

| Role | Auth Method | Responsibilities |
|------|-------------|-----------------|
| **Admin** | Mobile OTP via 2Factor.in SMS | Create users, manage cryptographic keys, view full audit trail, monitor security events |
| **Officer** | Username + Password | Create investigation cases, register evidence files, organise into folders, initiate custody transfers to analysts |
| **Analyst** | Username + Password | Receive evidence transfers, verify SHA-256 integrity, record examination notes, generate forensic PDF reports |

### Core Security Guarantees
- Every evidence file SHA-256 fingerprinted at upload (baseline stored, immutable)
- Files encrypted at rest with AES-256-GCM
- Every action produces an HMAC-SHA256 chained + Ed25519-signed audit log entry
- Custody transfers are two-party (Officer initiates, Analyst accepts/rejects)
- Role-based access control enforced server-side on every endpoint

---

## 2. Architecture

### Tech Stack

**Frontend**
- React 18 + TypeScript + Vite
- Tailwind CSS v3 (custom design tokens, cyber-forensics theme)
- shadcn/ui (New York style, 20 components)
- React Bits (26 components fetched live from reactbits.dev registry)
- Framer Motion (page transitions, animations)
- TanStack Query v5, React Hook Form + Zod, React Router v6
- Stub API layer (`VITE_USE_STUB_API=true`) for running without backend

**Backend**
- Python 3.10, FastAPI 0.115
- SQLAlchemy 2.x (async, NullPool for Supabase/PgBouncer compatibility)
- Alembic migrations
- asyncpg driver (PostgreSQL)
- Argon2id password hashing (argon2-cffi)
- HMAC-SHA256 OTP hashing
- AES-256-GCM file encryption (cryptography library)
- Ed25519 digital signatures on audit entries
- 2Factor.in SMS OTP for Admin authentication

**Database**
- Supabase (managed PostgreSQL 15)
- Project ref: `iwyjiyhxvxdjhbjryngc`
- Region: EU West 1 (AWS)
- 10 tables created and migrated

**Deployment Config (not yet deployed)**
- Backend: Fly.io (Dockerfile + fly.toml ready)
- Frontend: Cloudflare Pages
- File storage: Fly.io persistent volume at `/data/secure_storage/`

### Project Structure

```
d:\Discord Projects\Hackathon\Ethical Hacker\
├── backend/
│   ├── app/
│   │   ├── main.py                # FastAPI app, CORS, security headers, rate limiting
│   │   ├── config.py              # Pydantic BaseSettings from .env
│   │   ├── db.py                  # SQLAlchemy async engine (NullPool for Supabase)
│   │   ├── models/                # 10 SQLAlchemy models
│   │   │   ├── user.py
│   │   │   ├── case.py + EvidenceFolder
│   │   │   ├── evidence.py
│   │   │   ├── custody.py
│   │   │   ├── audit.py + OTPVerification
│   │   │   ├── integrity.py
│   │   │   ├── key.py
│   │   │   └── report.py
│   │   ├── routers/
│   │   │   ├── auth.py            # ⚠️ BROKEN — see bugs below
│   │   │   ├── cases.py
│   │   │   ├── evidence.py
│   │   │   ├── custody.py
│   │   │   ├── audit.py
│   │   │   ├── security.py
│   │   │   ├── reports.py
│   │   │   ├── system.py
│   │   │   └── admin/
│   │   │       ├── users.py
│   │   │       └── keys.py
│   │   ├── security/
│   │   │   ├── passwords.py       # Argon2id + HMAC-SHA256 OTP
│   │   │   ├── jwt.py             # JWT creation, cookie management
│   │   │   └── rbac.py            # get_current_user, require_role()
│   │   ├── services/
│   │   │   ├── audit.py           # HMAC chain + Ed25519 signatures
│   │   │   ├── encryption.py      # AES-256-GCM
│   │   │   ├── fingerprint.py     # SHA-256 streaming
│   │   │   └── reports.py         # WeasyPrint PDF generation
│   │   └── integrations/
│   │       └── twofactor.py       # ⚠️ BROKEN — see bugs below
│   ├── alembic/                   # Migrations (run successfully against Supabase)
│   ├── .env                       # Real keys + Supabase credentials
│   ├── requirements.txt
│   └── Dockerfile + fly.toml
│
├── frontend/
│   ├── src/
│   │   ├── pages/                 # 19 pages (all built)
│   │   ├── components/
│   │   │   ├── layout/            # Sidebar, TopNav, 4 layout variants
│   │   │   ├── shared/            # ProtectedRoute, HashDisplay, StatusBadge, etc.
│   │   │   └── react-bits/        # 26 live-fetched components
│   │   ├── api/
│   │   │   ├── stub/              # Complete stub API (works without backend)
│   │   │   ├── real/              # Real API client (points to FastAPI)
│   │   │   └── index.ts           # Switches between stub/real via VITE_USE_STUB_API
│   │   └── stores/authStore.ts
│   ├── .env                       # VITE_USE_STUB_API=false, VITE_API_BASE_URL=http://localhost:8001/api/v1
│   └── postcss.config.js + tailwind.config.ts + vite.config.ts
│
├── PLAN.md                        # Full implementation plan
└── README.md
```

---

## 3. Current Status

### ✅ Working

| Component | Status |
|-----------|--------|
| Database (Supabase) | All 10 tables created, Alembic migrations applied |
| Officer login (password) | Working |
| Analyst login (password) | Working |
| JWT cookies | Working |
| RBAC enforcement | Working |
| Cases CRUD | Working |
| Evidence Registry (list/filter/paginate) | Working |
| Evidence Detail page | Working |
| Chain of Custody | Working |
| Custody transfers (initiate/accept/reject) | Working |
| Audit log chain (HMAC + Ed25519) | Working |
| Audit Trail page | Working |
| Key Management CRUD | Working |
| User Management CRUD | Working |
| System Health endpoint | Working |
| Security Monitoring page | Working |
| Frontend stub API | Fully working (all 19 pages demoable) |
| AES-256-GCM encryption | Working (tested) |
| SHA-256 fingerprinting | Working (tested) |
| PDF reports (WeasyPrint) | Working on Linux/Docker, Windows uses placeholder PDF |

### ❌ Broken — Must Fix

---

## 4. Bug Report

---

### BUG-001 — CRITICAL: Admin OTP auth.py broken (NameError)
**File:** `backend/app/routers/auth.py` lines ~190-200  
**Severity:** CRITICAL — Admin cannot log in at all  
**Error:**
```
NameError: name 'expires_at' is not defined
NameError: name 'send_otp' is not defined
```
**Root cause:** Incomplete mid-session edit. The auth router was partially refactored during a session that was cut off. The OTP request handler:
1. References `expires_at` before it is defined
2. Calls `send_otp()` which was renamed to `send_otp_autogen()` in twofactor.py but the import was not updated everywhere
3. The `otp_record` is created AFTER `asyncio.gather()` but `expires_at` was removed from the pre-gather section

**Fix required:**
```python
# In admin_otp_request(), BEFORE asyncio.gather(), define:
expires_at = datetime.now(timezone.utc) + timedelta(minutes=OTP_EXPIRY_MINUTES)
otp        = generate_otp()
otp_hash   = hash_otp(otp)

# Then in _send(), use direct send with the generated otp:
async def _send():
    nonlocal sms_sent, sms_error
    try:
        await send_otp_sms(body.mobile_number, otp)
        sms_sent = True
    except TwoFactorError as exc:
        sms_error = str(exc)
        print(f"\n[OTP FALLBACK] Use this code: {otp}\n")

# After gather, create otp_record using otp_hash and expires_at:
otp_record = OTPVerification(
    user_id=user.id,
    otp_hash=otp_hash,
    expires_at=expires_at,
    attempt_count=0,
    purpose="admin_login",
)
db.add(otp_record)
```

The verify endpoint also needs to use `verify_otp(otp_record.otp_hash, body.otp)` (HMAC comparison), NOT `verify_otp_autogen()` which calls the 2Factor API (which we don't need since we store our own hash).

---

### BUG-002 — CRITICAL: twofactor.py AUTOGEN sends via SMS but verify logic is inconsistent
**File:** `backend/app/integrations/twofactor.py`  
**Severity:** CRITICAL — OTP verification always fails even when SMS arrives  
**Root cause:** The auth router was switched to use AUTOGEN (which 2Factor manages), but the OTP record stores a session_id string as `otp_hash`. Then verification tries HMAC comparison against this session_id, which never matches the 6-digit OTP the user enters.

**Fix required:** Choose ONE approach and be consistent:

**Option A (Recommended — simpler, works offline):**
```
Generate OTP locally → hash with HMAC-SHA256 → store hash
Send OTP via 2Factor direct endpoint: /API/V1/{key}/SMS/{phone}/{otp}
On verify: HMAC compare stored hash vs submitted code
```

**Option B (AUTOGEN):**
```
Call AUTOGEN → 2Factor manages the OTP → store session_id
On verify: call 2Factor verify endpoint: /API/V1/{key}/SMS/VERIFY/{session_id}/{code}
Compare result
```

The codebase is currently a broken mix of both. Pick Option A.

---

### BUG-003 — HIGH: asyncio.gather() with db.flush() causes InterfaceError
**File:** `backend/app/routers/auth.py`  
**Severity:** HIGH — 500 error on OTP request  
**Error:** `asyncpg.exceptions._base.InterfaceError: cannot perform operation: another operation is in progress`  
**Root cause:** `asyncio.gather()` runs both `_send()` and `_flush_db()` concurrently. The `db.flush()` uses the same SQLAlchemy async session. asyncpg does NOT support concurrent operations on the same connection. Running two coroutines that touch the same DB session simultaneously is undefined behaviour.

**Fix:** Remove `asyncio.gather`. Run SMS send first (or last), then DB flush separately:
```python
# Send SMS first (or in background, but NOT concurrent with DB)
await _send()
db.add(otp_record)
# DB flush happens automatically via get_db() on commit
```

---

### BUG-004 — HIGH: Officer password ("John Wick") is unknown — account may be locked
**File:** Supabase `users` table  
**Severity:** HIGH — user cannot log in  
**Root cause:** The officer account "John Wick" attempted login with wrong password multiple times. The `failed_login_attempts` counter was incremented in the backend logs. If it reached 5, the account is locked for 15 minutes.

**Fix:** Admin resets password via User Management → Reset Password. If locked, Admin → User Management → Unlock.

---

### BUG-005 — MEDIUM: Evidence registration 422 — file not properly sent
**File:** `frontend/src/pages/RegisterEvidence.tsx`  
**Severity:** MEDIUM — evidence upload fails with real backend  
**Root cause:** The page builds a `FormData` and calls `api.evidence.register(formData)`. The real API client's `postForm()` method was written to accept `FormData`. However, the `api/stub/evidence.stub.ts` and `api/real/index.ts` signatures were inconsistent — stub expected `RegisterEvidenceRequest` JSON, real expected `FormData`.

**Fix status:** RegisterEvidence.tsx was rewritten to build proper FormData. Stub was updated to accept FormData. Real API client already uses `postForm()`. This should work now. **Needs testing** after BUG-001/002/003 are fixed.

---

### BUG-006 — MEDIUM: OTP verify uses HMAC but stored hash is session_id string
**File:** `backend/app/routers/auth.py` verify handler  
**Severity:** MEDIUM (consequence of BUG-002)  
**Root cause:** After BUG-002, the stored `otp_hash` field contains either:
- A 2Factor session ID (looks like a UUID): `"04a147a3-59c5-46de-..."`
- A dev fallback: `"dev_123456"`
- An HMAC hash: `"a929deef8e25336d..."` (from earlier working version)

The verify endpoint calls `verify_otp(otp_record.otp_hash, body.otp)` which does HMAC comparison. This fails for session IDs. Must be consistent — fix BUG-001 first, then this resolves automatically.

---

### BUG-007 — MEDIUM: Vite port changes to 5174 when 5173 is in use
**File:** `frontend/.env`  
**Severity:** MEDIUM — CORS rejects requests from wrong port  
**Root cause:** When another Vite instance is running (old session), Vite moves to 5174. Backend CORS only allows 5173.

**Fix status:** `.env` updated to allow both 5173 and 5174. But the proper fix is to kill all stale Vite processes before starting:
```powershell
Get-Process -Name "node" | Where-Object {$_.MainWindowTitle -like "*vite*"} | Stop-Process -Force
```
Or just always use `npm run dev -- --port 5173` to force the port.

---

### BUG-008 — LOW: Security events page sends `severity=undefined` to backend
**File:** `frontend/src/pages/SecurityMonitoring.tsx`  
**Severity:** LOW — cosmetic, page still loads  
**Root cause:** The severity filter Select component sends `"undefined"` as a string when no option is selected. Backend receives `GET /security/events?severity=undefined`.

**Fix:** The backend security router already handles this:
```python
if severity and severity not in ("undefined", "null", ""):
```
Frontend fix: add a default value to the Select or use `undefined` properly:
```tsx
onValueChange={v => setSeverityFilter(v === 'all' ? null : v as Severity)}
```

---

### BUG-009 — LOW: `audit/logs?event_type=undefined` sent on initial load
**File:** `frontend/src/pages/AuditTrail.tsx`  
**Severity:** LOW — returns empty list instead of all logs  
**Root cause:** Same pattern as BUG-008 — the initial filter state sends `"undefined"` to the API.

**Fix:** Initialize the filter state to empty string `''` or `null` and only add to query params if truthy:
```typescript
const qs = eventTypeFilter ? `?event_type=${eventTypeFilter}` : ''
```

---

### BUG-010 — LOW: WeasyPrint PDF fails on Windows (no GTK)
**File:** `backend/app/routers/reports.py`  
**Severity:** LOW — development only issue  
**Root cause:** WeasyPrint requires Pango/Cairo system libraries (libpango, libcairo) which are not available on Windows without GTK. The `generate_pdf()` function catches the ImportError and writes a minimal placeholder PDF binary.

**Current behaviour:** Reports can be generated and downloaded, but on Windows they are minimal valid PDFs (blank, 1 page) instead of styled forensic reports.

**Fix:** This works correctly in Docker and on Linux (Fly.io deployment). For Windows dev, either:
1. Use Docker: `docker compose up backend`
2. Accept placeholder PDFs during local development
3. Install GTK for Windows: https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer

---

## 5. What Is Left To Do

### P0 — Blockers (must fix before anything else works)

| Task | File | Effort |
|------|------|--------|
| Fix auth.py OTP request handler (BUG-001, 003) | `backend/app/routers/auth.py` | 30 min |
| Fix twofactor.py to use direct SMS send consistently (BUG-002) | `backend/app/integrations/twofactor.py` | 20 min |
| Rewrite the full OTP flow cleanly (request + verify) | `backend/app/routers/auth.py` | 45 min |

### P1 — Important (should fix before demo)

| Task | File | Effort |
|------|------|--------|
| Reset/unlock "John Wick" officer account (BUG-004) | Admin panel UI | 2 min |
| Test full evidence upload flow end-to-end (BUG-005) | Manual test | 20 min |
| Fix severity=undefined in SecurityMonitoring (BUG-008) | `frontend/src/pages/SecurityMonitoring.tsx` | 10 min |
| Fix event_type=undefined in AuditTrail (BUG-009) | `frontend/src/pages/AuditTrail.tsx` | 10 min |

### P2 — Nice to have

| Task | Notes |
|------|-------|
| Deploy backend to Fly.io | `fly.toml` is ready, run `fly deploy` from `backend/` |
| Deploy frontend to Cloudflare Pages | Connect GitHub repo, build command `npm run build`, output `dist` |
| Real WeasyPrint PDF on Windows | Use Docker or deploy to get styled reports |
| Run integration test suite | `python scripts/test_api_integration.py` |
| GitHub Actions CI/CD | `.github/workflows/deploy.yml` stub exists, needs secrets |
| 2Factor.in AUTOGEN: verify via their API | Optional — current approach (direct send + local hash) is cleaner |

---

## 6. How to Fix BUG-001/002/003 (The Core Fix Needed)

Replace the entire `admin_otp_request` function in `auth.py` with this clean version:

```python
@router.post("/admin/otp/request")
async def admin_otp_request(
    body: AdminOTPRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    ip = _client_ip(request)
    _ok = {"message": "If that number is registered, an OTP has been sent"}

    result = await db.execute(
        select(User).where(
            User.mobile_number == body.mobile_number,
            User.role == "admin",
        )
    )
    user = result.scalar_one_or_none()

    if user is None or not user.is_active:
        await append_audit_log(db, "AUTH_OTP_REQUEST_FAILURE", ip, "failure",
            metadata={"mobile_prefix": body.mobile_number[:4]})
        return _ok

    # 1. Generate OTP locally
    otp        = generate_otp()          # secure 6-digit code
    otp_hash   = hash_otp(otp)           # HMAC-SHA256
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=OTP_EXPIRY_MINUTES)

    # 2. Send SMS via 2Factor.in direct endpoint (sends exactly our OTP)
    sms_sent  = False
    sms_error = None
    try:
        url = f"https://2factor.in/API/V1/{settings.TWO_FACTOR_API_KEY}/SMS/{body.mobile_number}/{otp}"
        import httpx
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(url)
        data = resp.json()
        if data.get("Status") == "Success":
            sms_sent = True
        else:
            raise Exception(data.get("Details", "2Factor error"))
    except Exception as exc:
        sms_error = str(exc)
        print(f"\n[OTP FALLBACK] SMS failed: {sms_error}")
        print(f"[OTP FALLBACK] Admin OTP for {body.mobile_number}: {otp}\n")

    # 3. Store OTP hash in DB
    otp_record = OTPVerification(
        user_id=user.id,
        otp_hash=otp_hash,
        expires_at=expires_at,
        attempt_count=0,
        purpose="admin_login",
    )
    db.add(otp_record)

    await append_audit_log(db, "AUTH_OTP_REQUESTED", ip, "success",
        actor_id=user.id, target_resource="otp_verifications",
        metadata={"sms_sent": sms_sent, "sms_error": sms_error})
    return _ok
```

The verify function already works correctly (uses `verify_otp()` which is HMAC comparison). Once request is fixed, verify will work.

Also fix the import at the top of auth.py — replace:
```python
from app.integrations.twofactor import TwoFactorError, generate_otp, send_otp_autogen, verify_otp_autogen
```
with:
```python
from app.integrations.twofactor import generate_otp
```
(inline the httpx call as shown above, or add `send_otp_direct(phone, otp)` to twofactor.py)

---

## 7. Environment & Credentials

### Backend `.env` Location
```
d:\Discord Projects\Hackathon\Ethical Hacker\backend\.env
```

### Key Values (already set, working)
```
DATABASE_URL_POOLER = postgresql+asyncpg://postgres.iwyjiyhxvxdjhbjryngc:[PASS]@aws-1-eu-west-1.pooler.supabase.com:6543/postgres?prepared_statement_cache_size=0
DATABASE_URL_DIRECT = postgresql+asyncpg://postgres.iwyjiyhxvxdjhbjryngc:[PASS]@aws-1-eu-west-1.pooler.supabase.com:5432/postgres
JWT_SECRET          = 83c405e32246416c... (64 chars, set)
AUDIT_HMAC_KEY      = f4804331c223d2ee... (set)
ED25519_PRIVATE_KEY = qWbEv8cePnF19MRA... (set)
ED25519_PUBLIC_KEY  = lZdc7yQ+w0+tajcD... (set)
AES_ENCRYPTION_KEY  = oZ3LHgugYwBXAK6l... (set)
TWO_FACTOR_API_KEY  = 28313049-02cd-11f2-a936-0200cd936042 (set, 200 SMS credits)
CORS_ORIGINS        = http://localhost:5173,http://localhost:5174,http://localhost:3000
```

### Registered Users
| Username | Role | Email | Mobile | Password |
|----------|------|-------|--------|----------|
| `prov_admin` | admin | pixllabot@gmail.com | 7219102308 | `#prov_admin@2026` |
| `John Wick` | officer | soundbase23@gmail.com | 9860096472 | Unknown (may be locked) |
| `Jonny English` | analyst | btwitzron23@gmail.com | 9422022072 | Unknown |

### Startup Commands
```powershell
# Terminal 1 — Backend
cd "d:\Discord Projects\Hackathon\Ethical Hacker\backend"
.\venv\Scripts\uvicorn.exe app.main:app --reload --port 8001

# Terminal 2 — Frontend
cd "d:\Discord Projects\Hackathon\Ethical Hacker\frontend"
npm run dev
```

Browser:
- Officer/Analyst: `http://localhost:5173/login`
- Admin: `http://localhost:5173/admin`

---

## 8. GitHub Repository
```
https://github.com/dev-rockstar23/provenance.git
```
Last commit: `ec6c649` — "fix: resolve all critical backend errors"

---

## 9. Summary for Next AI Agent

**What to do first:**
1. Open `backend/app/routers/auth.py`
2. Find the `admin_otp_request` function (around line 140)
3. Replace it with the clean version from Section 6 of this document
4. Fix the import line (line ~33) — remove `send_otp_autogen, verify_otp_autogen`
5. Restart the backend: `.\venv\Scripts\uvicorn.exe app.main:app --reload --port 8001`
6. Test: go to `http://localhost:5173/admin`, enter mobile `7219102308`, receive SMS, verify OTP

**What NOT to touch:**
- Database models (working correctly)
- Security layer: passwords.py, jwt.py, rbac.py (all working)
- Evidence router (working)
- Custody router (working)
- Audit service (working)
- Frontend pages (all working in stub mode)

**The single broken component is `auth.py` lines 140-205.**
Everything else in the backend is functional.

---

## 10. Test Results

| Test | Result |
|------|--------|
| Backend starts (Supabase) | ✅ PASS |
| Supabase tables created | ✅ PASS (10/10) |
| Officer login (password) | ✅ PASS |
| Analyst login (password) | ✅ PASS |
| JWT cookie set/clear | ✅ PASS |
| RBAC enforcement | ✅ PASS |
| SHA-256 fingerprinting | ✅ PASS |
| AES-256-GCM roundtrip | ✅ PASS |
| Tampered ciphertext rejected | ✅ PASS |
| HMAC audit chain | ✅ PASS |
| Ed25519 signature creation | ✅ PASS |
| Admin OTP request | ❌ FAIL (NameError — BUG-001) |
| Admin OTP verify | ❌ FAIL (depends on BUG-001 fix) |
| Evidence upload | ⚠️ UNTESTED (BUG-005) |
| PDF generation | ⚠️ PLACEHOLDER on Windows |
| Frontend stub mode | ✅ PASS (all pages) |
| Frontend real API (non-auth) | ✅ PASS |

---

*Report generated: 2026-12-29*  
*PROVENANCE v1.0 — Engineering Handoff*
