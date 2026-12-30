# PROVENANCE
### Digital Evidence Provenance & Custody Management System
> *Every Evidence. Every Transfer. Every Trace.*

---

## What is PROVENANCE?

PROVENANCE is a cyber-forensics evidence management platform that maintains the **integrity, authenticity, traceability, and accountability** of digital evidence throughout its lifecycle.

Three role-based panels:
| Role | Auth | Capabilities |
|---|---|---|
| **Admin** | Mobile OTP via 2Factor.in | User management, key lifecycle, audit trail, IP tracking |
| **Officer** | Username + Password | Cases, evidence folders, evidence upload + SHA-256, and audited folder handoffs to analysts |
| **Analyst** | Username + Password | Receive evidence, verify integrity, examine, generate reports |

Folder handoffs create a separate custody request for each eligible file. Analysts review and accept or reject each incoming item from their dashboard; custody changes only after acceptance.

**Security guarantees:**
- Every evidence file is SHA-256 fingerprinted at intake and AES-256-GCM encrypted at rest
- Every action produces an HMAC-chained, Ed25519-signed audit log entry
- Evidence baseline hash is immutable after registration
- All files stored outside the web root, accessed only through authenticated API

---

## Quick Start

### 1. Prerequisites
- **Node.js 20+** and **npm 10+**
- **Python 3.10+**
- A **Supabase** project (free tier works)
- A **2Factor.in** account for Admin SMS OTP

### 2. Clone & prepare

```bash
git clone <repo>
cd "Ethical Hacker"
```

### 3. Backend setup

```bash
cd backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux/macOS

# Install dependencies
pip install -r requirements.txt

# Generate cryptographic keys
python scripts/generate_keys.py

# Configure environment
cp .env.example .env
# → Edit .env:
#   1. Set DATABASE_URL_DIRECT and DATABASE_URL_POOLER (from Supabase dashboard)
#   2. Paste the generated JWT_SECRET, AUDIT_HMAC_KEY, ED25519_*, AES_ENCRYPTION_KEY
#   3. Set TWO_FACTOR_API_KEY (from your 2factor.in dashboard)
#   4. Set CORS_ORIGINS=http://localhost:5173
```

### 4. Run Alembic migrations (bootstraps the core schema and applies incremental changes)

```bash
# From backend/ with venv active:
alembic upgrade head
```

### 5. Start the backend

```bash
uvicorn app.main:app --reload --port 8000
# → API running at http://localhost:8000
# → Swagger docs at http://localhost:8000/docs (dev mode only)
```

### 6. Frontend setup

```bash
cd frontend
npm install

# Configure environment
cp .env.example .env
# VITE_API_BASE_URL=http://localhost:8000/api/v1
# VITE_USE_STUB_API=false   ← set to false to use real backend

npm run dev
# → App running at http://localhost:5173
```

### 7. Create your first Admin account

```bash
# From backend/ with venv active:
python scripts/create_admin.py
# → Prompts for username, email, mobile number
```

---

## Stub API (Frontend without Backend)

Set `VITE_USE_STUB_API=true` in `frontend/.env` to run the frontend without a backend.

Pre-loaded stub credentials:
| Role | Username | Password / Method |
|---|---|---|
| Officer | `off.verma` | `password123` |
| Analyst | `ana.mehta` | `password123` |
| Admin | mobile `9876543210` | OTP: `123456` |

Each browser tab has its own demo login. In a new tab, choose the appropriate role
and sign in; an unauthenticated tab opens the login page instead of defaulting to Officer.

---

## Environment Variables

### Backend (`backend/.env`)

| Variable | Description |
|---|---|
| `DATABASE_URL_DIRECT` | Supabase direct connection (port 5432) — Alembic only |
| `DATABASE_URL_POOLER` | Supabase pooler (port 6543) — FastAPI runtime |
| `JWT_SECRET` | Min 64 chars — generate with `scripts/generate_keys.py` |
| `AUDIT_HMAC_KEY` | 64-char HMAC key for audit chain |
| `ED25519_PRIVATE_KEY` | Base64 Ed25519 private key |
| `ED25519_PUBLIC_KEY` | Base64 Ed25519 public key |
| `AES_ENCRYPTION_KEY` | Base64 32-byte AES-256 key |
| `TWO_FACTOR_API_KEY` | 2Factor.in API key |
| `CORS_ORIGINS` | Comma-separated allowed origins |
| `SECURE_STORAGE_PATH` | Evidence storage directory (default: `./secure_storage`) |
| `STORAGE_BACKEND` | `local`, `r2`, or `supabase` |
| `R2_ACCOUNT_ID`, `R2_BUCKET_NAME` | Cloudflare R2 account and private bucket |
| `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` | Bucket-scoped R2 S3 credentials |
| `SUPABASE_STORAGE_ENDPOINT` | Supabase project's S3-compatible Storage endpoint |
| `SUPABASE_STORAGE_REGION`, `SUPABASE_STORAGE_BUCKET_NAME` | Supabase project region and private bucket |
| `SUPABASE_STORAGE_ACCESS_KEY_ID`, `SUPABASE_STORAGE_SECRET_ACCESS_KEY` | Supabase Storage S3 credentials |
| `ENV` | `development` or `production` |

Supabase PostgreSQL stores application records; evidence and report files are
stored separately. For durable evidence storage, use a private Supabase Storage
bucket and set `STORAGE_BACKEND=supabase`. The default `local` backend is not
persistent on Render Free. Keep storage credentials in Render environment
variables, never in source control. The migration utility
`python -m scripts.migrate_storage_to_supabase` copies accessible local files
and updates their database references; run it only while those source files
remain available.

Create the bucket and obtain the endpoint, region, and S3 credentials from
**Supabase Dashboard → Storage → S3 Connection**. Supabase S3 access keys are
server-side credentials with broad bucket access and bypass Storage RLS; never
put them in frontend variables or source control.

### Frontend (`frontend/.env`)

| Variable | Description |
|---|---|
| `VITE_API_BASE_URL` | Backend API base URL |
| `VITE_USE_STUB_API` | `true` = stub, `false` = real backend |

---

## Supabase Connection Strings

Find these in: **Supabase Dashboard → Project Settings → Database**

```
# Direct (port 5432) — migrations
DATABASE_URL_DIRECT=postgresql+asyncpg://postgres.[REF]:[PASS]@db.[REF].supabase.co:5432/postgres

# Pooler (port 6543) — runtime
DATABASE_URL_POOLER=postgresql+asyncpg://postgres.[REF]:[PASS]@aws-0-ap-south-1.pooler.supabase.com:6543/postgres?prepared_statement_cache_size=0
```

> ⚠️ Supabase free tier pauses inactive projects after 7 days. Un-pause from the dashboard if the app stops responding.

### Merge a local SQLite database

The one-off migration script defaults to a read-only dry run. It merges users
and cases without overwriting production rows, archives the source audit chain
in `legacy_audit_archive` instead of altering the live audit chain, and skips
temporary OTP challenges. Existing production password hashes are never
replaced. Environment secrets are not database records and are not migrated.

Rotate any secrets exposed in chat and update the local environment file before
running the script. Never paste connection strings or keys into chat or source
control. From the backend directory, first run a dry run:

```powershell
python scripts\migrate_local_sqlite_to_supabase.py `
  --source "C:\path\to\backend\provenance_dev.db" `
  --env-file "C:\path\to\backend\.env" `
  --expected-project-ref "<SUPABASE_PROJECT_REF>"
```

Review the counts and resolve any reported conflicts before rerunning with
`--apply`. The script creates a local SQLite backup and commits the target
changes in one transaction. Archived audit signatures are preserved verbatim;
the script checks hash-link continuity but does not claim cryptographic
verification.

---

## Deployment

The frontend is deployed to Cloudflare Pages, the FastAPI backend runs on
Render, and PostgreSQL runs on Supabase. Evidence and reports can use a private
Supabase Storage bucket; configure it separately from the database connection.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, shadcn/ui, Framer Motion |
| Backgrounds | React Bits (live-fetched from reactbits.dev) |
| State | TanStack Query v5, React Hook Form, Zod |
| Backend | Python 3.11, FastAPI 0.115, Pydantic v2 |
| ORM | SQLAlchemy 2.x (async), Alembic |
| Database | Supabase (PostgreSQL 15) via asyncpg |
| Security | Argon2id, AES-256-GCM, Ed25519, SHA-256, HMAC |
| SMS OTP | 2Factor.in |
| PDF | WeasyPrint + Jinja2 |
| Hosting | Cloudflare Pages + Render + Supabase |

---

## API Documentation

Available at `http://localhost:8000/docs` in development mode.

All endpoints are prefixed with `/api/v1`.

---

## Security Notes

- Evidence files are **never served directly** — only through authenticated `GET /evidence/{id}/download`
- The `evidence.sha256_hash` baseline is **immutable** after registration — never overwritten
- Audit logs have **INSERT-only** database permission — no UPDATE or DELETE
- All passwords use **Argon2id** (PHC winner, OWASP recommended parameters)
- JWT cookies are `HttpOnly; Secure; SameSite=Strict` in production
- CORS never uses `allow_origins=["*"]` with credentials

---

*PROVENANCE — Built with engineering discipline. Every security control is real.*
