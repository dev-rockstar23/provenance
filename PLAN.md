# PROVENANCE — Master Implementation Plan
> **EVERY EVIDENCE. EVERY TRANSFER. EVERY TRACE.**
> Digital Evidence Provenance & Custody Management System

---

## CONFIRMED DECISIONS
- Build order: Frontend first (stub API layer), then Backend
- Deployment: Cloudflare Pages (frontend) + Fly.io (backend) + Supabase (PostgreSQL)
- SMS OTP: 2Factor.in REAL SMS for Admin authentication
- Workspace: `d:\Discord Projects\Hackathon\Ethical Hacker\`

---

## STATUS

| Phase | Status |
|-------|--------|
| F0: Scaffold + Design System | ✅ IN PROGRESS |
| F1: Layout + Auth Pages | 🔲 TODO |
| F2: Admin Panel | 🔲 TODO |
| F3: Officer Panel | 🔲 TODO |
| F4: Analyst Panel | 🔲 TODO |
| F5: Polish + a11y | 🔲 TODO |
| B0: Backend Scaffold | 🔲 TODO |
| B1: Database | 🔲 TODO |
| B2: Authentication | 🔲 TODO |
| B3: Audit Service | 🔲 TODO |
| B4: Admin API | 🔲 TODO |
| B5: Forensic Engine | 🔲 TODO |
| B6: Analyst API | 🔲 TODO |
| B7: PDF Reports | 🔲 TODO |
| B8: Security Hardening | 🔲 TODO |
| B9: Integration | 🔲 TODO |
| B10: Deployment | 🔲 TODO |
| B11: QA + Security | 🔲 TODO |

---

## 1. Product Vision

PROVENANCE is a cyber-forensics evidence management platform that maintains the integrity,
authenticity, traceability, and accountability of digital evidence throughout its entire lifecycle.

Core philosophy: Every meaningful action produces an immutable audit log entry chained via
HMAC-SHA256 and signed with Ed25519. Every evidence file is fingerprinted with SHA-256 at
intake, stored encrypted (AES-256-GCM), and re-verified on demand.

---

## 2. Visual System

### Color Tokens
```css
--color-bg-primary:    #070A12   /* Obsidian */
--color-bg-secondary:  #0B1020   /* Deep Navy */
--color-bg-surface:    #111827   /* Graphite */
--color-bg-elevated:   #161E2E   /* Elevated Surface */
--color-accent-cyan:   #00D1FF   /* Electric Cyan — active interactions */
--color-accent-blue:   #2979FF   /* Cyber Blue */
--color-accent-violet: #8B5CF6   /* Neon Violet */
--color-status-verified: #22C55E
--color-status-warning:  #F59E0B
--color-status-critical: #EF4444
--color-status-info:     #38BDF8
```

### Typography
- **Inter** — body text
- **JetBrains Mono** — SHA-256 hashes, evidence UIDs, all technical identifiers

### React Bits Components (all live-fetched from registry)
See `src/components/react-bits/` — 26 components fetched.

---

## 3. Three Panels

| Role | Auth | Key Capabilities |
|------|------|-----------------|
| Admin | Mobile OTP (2Factor.in SMS) | User management, key lifecycle, audit trail, IP tracking |
| Officer | Username + Password | Cases, evidence upload, SHA-256, custody transfers |
| Analyst | Username + Password | Receive evidence, verify integrity, examine, generate reports |

---

## 4. 17 Pages

1. Login — LetterGlitch bg, role tabs
2. Admin OTP Verify — Radar bg, 6-digit input
3. Admin Dashboard — DotGrid bg, MagicBento stats
4. Officer Dashboard — SpotlightCard evidence items
5. Analyst Dashboard — AnimatedList incoming transfers
6. Evidence Registry — GridMotion bg, paginated table
7. Register Evidence — Stepper, DecryptedText hash reveal
8. Evidence Detail — TechText hash, 3 tabs
9. Evidence Verification — ElectricBorder + DecryptedText + ShinyText/GlitchText result
10. Chain of Custody — WebThreads bg, ScrollStack timeline
11. Cases — table + create modal
12. Audit Trail — HMAC chain banner, expandable logs
13. Security Monitoring — SplitFlapText feed, Topography bg
14. User Management — user table with IP column
15. Reports — generate + download PDF
16. System Health — FaultyTerminal on degraded state
17. User Profile — login history, password change

---

## 5. API Endpoints (all prefixed /api/v1)

### Auth
- POST /auth/login
- POST /auth/logout
- GET /auth/me
- POST /auth/admin/otp/request
- POST /auth/admin/otp/verify

### Admin - Users
- GET/POST /admin/users
- GET/PUT /admin/users/{id}
- PATCH /admin/users/{id}/activate|deactivate|unlock|reset-password

### Admin - Keys
- GET/POST /admin/keys
- GET/PUT /admin/keys/{key_uid}
- POST /admin/keys/{key_uid}/assign|rotate|revoke|retire

### Cases
- GET/POST /cases
- GET/PUT /cases/{id}
- PATCH /cases/{id}/status
- GET/POST /cases/{id}/folders

### Evidence
- GET/POST /evidence
- GET/PATCH /evidence/{id}
- GET /evidence/{id}/download
- POST /evidence/{id}/verify
- GET /evidence/{id}/verifications
- POST /evidence/{id}/examinations

### Custody
- GET /custody/{evidence_id}
- POST /custody/transfer
- GET /custody/transfers/incoming|outgoing
- PUT /custody/transfers/{id}/accept|reject

### Audit
- GET /audit/logs
- GET /audit/logs/{event_id}
- POST /audit/verify-chain

### Reports
- GET/POST /reports
- GET /reports/{uid}
- GET /reports/{uid}/download

### System
- GET /system/health

---

## 6. Database Tables (12)

1. users — id, username, email, mobile_number, password_hash, role, is_active, last_login_ip, failed_login_attempts, locked_until
2. roles — id, name, description
3. permissions — id, role_id, action, resource
4. cases — id, case_reference, title, description, category, status, created_by
5. evidence — id, evidence_uid, case_id, folder_id, sha256_hash (IMMUTABLE BASELINE), storage_path, integrity_status, lifecycle_status
6. evidence_folders — id, case_id, folder_name, created_by
7. custody_events — id, evidence_id, from_custodian, to_custodian, status, transfer_reason
8. integrity_checks — id, evidence_id, performed_by, calculated_hash, baseline_hash, result
9. key_records — id, key_uid, label, scope, version, status, assigned_officer, assigned_analyst
10. audit_logs — id BIGSERIAL, event_id UUID, actor_id, event_type, previous_hash, current_hash, ed25519_signature (INSERT-ONLY)
11. otp_verifications — id, user_id, otp_hash, expires_at, used_at, attempt_count, purpose
12. reports — id, report_uid, case_id, evidence_id, generated_by, report_type, storage_path

---

## 7. Engineering Rules

1. Never write React Bits component code from memory — always fetch from registry
2. After fetching a React Bits component, read actual prop types before using it
3. Never animate success state before the server confirms it
4. evidence.sha256_hash is IMMUTABLE after registration — never overwrite on mismatch
5. Files in secure_storage/ are NEVER served directly by web server
6. argon2-cffi verify(): hashed is FIRST argument, plain is SECOND
7. Never use allow_origins=["*"] with allow_credentials=True
8. Supabase pooler (port 6543) requires prepared_statement_cache_size=0
9. Alembic uses direct connection (port 5432), never the pooler
10. VITE_USE_STUB_API=true for frontend dev, false for integration

---

## 8. Quick-Start

```bash
# Frontend (stub mode)
cd "d:\Discord Projects\Hackathon\Ethical Hacker\frontend"
npm install
npm run dev
# → http://localhost:5173

# Backend (after frontend complete)
cd "d:\Discord Projects\Hackathon\Ethical Hacker\backend"
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

---

*PROVENANCE Master Implementation Plan*
*Build with engineering discipline. Every security control must be real. Every animation must wait for the server.*
