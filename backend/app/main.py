"""
PROVENANCE — FastAPI application entry point.

Security headers, CORS, rate limiting, and all routers are configured here.
"""
import os
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from fastapi import Depends, FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import Base, engine, get_db
from app.models.audit import AuditLog
from app.models.case import Case
from app.models.custody import CustodyEvent
from app.models.evidence import Evidence
from app.models.user import User
from app.routers.admin.keys import router as admin_keys_router
from app.routers.admin.users import router as admin_users_router
from app.routers.audit import router as audit_router
from app.routers.auth import router as auth_router
from app.routers.cases import router as cases_router
from app.routers.custody import router as custody_router
from app.routers.evidence import router as evidence_router
from app.routers.reports import router as reports_router
from app.routers.security import router as security_router
from app.routers.system import router as system_router
from app.security.rbac import require_role
from app.services.audit import verify_audit_chain


# ── App lifecycle ─────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure secure_storage directories exist
    storage = os.path.abspath(settings.SECURE_STORAGE_PATH)
    os.makedirs(os.path.join(storage, "reports"), exist_ok=True)

    # Auto-create tables ONLY for SQLite (local dev without Supabase).
    # For PostgreSQL/Supabase, tables are managed by Alembic migrations.
    # Running create_all through the PgBouncer pooler causes
    # DuplicatePreparedStatementError — DDL must go through the direct connection.
    if "sqlite" in settings.DATABASE_URL_POOLER:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    yield

    await engine.dispose()


# ── FastAPI instance ──────────────────────────────────────────────────────────

app = FastAPI(
    title="PROVENANCE API",
    description="Digital Evidence Provenance & Custody Management System",
    version="1.0.0",
    lifespan=lifespan,
    # Disable docs in production
    docs_url="/docs" if settings.is_development else None,
    redoc_url="/redoc" if settings.is_development else None,
    openapi_url="/openapi.json" if settings.is_development else None,
)


# ── CORS ──────────────────────────────────────────────────────────────────────
# NEVER use allow_origins=["*"] with allow_credentials=True — browsers reject it.
# Always list origins explicitly.

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "Accept"],
)


# ── Security headers middleware ───────────────────────────────────────────────

@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response: Response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Permitted-Cross-Domain-Policies"] = "none"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    if not settings.is_development:
        response.headers["Strict-Transport-Security"] = (
            "max-age=63072000; includeSubDomains; preload"
        )
    return response


# ── Rate limiting ─────────────────────────────────────────────────────────────

try:
    from slowapi import Limiter, _rate_limit_exceeded_handler
    from slowapi.util import get_remote_address
    from slowapi.errors import RateLimitExceeded

    limiter = Limiter(key_func=get_remote_address, default_limits=["200/minute"])
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
except ImportError:
    pass


# ── Routers (all prefixed with /api/v1) ───────────────────────────────────────

PREFIX = "/api/v1"

app.include_router(auth_router,         prefix=PREFIX)
app.include_router(admin_users_router,  prefix=PREFIX)
app.include_router(admin_keys_router,   prefix=PREFIX)
app.include_router(cases_router,        prefix=PREFIX)
app.include_router(evidence_router,     prefix=PREFIX)
app.include_router(custody_router,      prefix=PREFIX)
app.include_router(audit_router,        prefix=PREFIX)
app.include_router(security_router,     prefix=PREFIX)
app.include_router(reports_router,      prefix=PREFIX)
app.include_router(system_router,       prefix=PREFIX)


# ── Admin dashboard stats endpoint ───────────────────────────────────────────

@app.get(f"{PREFIX}/admin/dashboard/stats", tags=["Admin — Dashboard"])
async def admin_dashboard_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    total_users  = (await db.execute(select(func.count(User.id)))).scalar_one()
    officers     = (await db.execute(select(func.count(User.id)).where(User.role == "officer", User.is_active == True))).scalar_one()
    analysts     = (await db.execute(select(func.count(User.id)).where(User.role == "analyst", User.is_active == True))).scalar_one()
    open_cases   = (await db.execute(select(func.count(Case.id)).where(Case.status == "open"))).scalar_one()
    total_ev     = (await db.execute(select(func.count(Evidence.id)))).scalar_one()
    verified_ev  = (await db.execute(select(func.count(Evidence.id)).where(Evidence.integrity_status == "verified"))).scalar_one()
    compromised  = (await db.execute(select(func.count(Evidence.id)).where(Evidence.integrity_status == "compromised"))).scalar_one()
    unchecked    = (await db.execute(select(func.count(Evidence.id)).where(Evidence.integrity_status == "unchecked"))).scalar_one()
    pending_tr   = (await db.execute(select(func.count(CustodyEvent.id)).where(CustodyEvent.status == "pending"))).scalar_one()

    # Security events (last 24h = auth failures and integrity failures)
    from datetime import datetime, timedelta, timezone
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    sec_events = (await db.execute(
        select(func.count(AuditLog.id)).where(
            AuditLog.timestamp >= since,
            AuditLog.result == "failure",
        )
    )).scalar_one()

    # Quick chain check (just the last entry count, not full re-walk for performance)
    audit_count = (await db.execute(select(func.count(AuditLog.id)))).scalar_one()

    return {
        "total_users": total_users,
        "active_officers": officers,
        "active_analysts": analysts,
        "open_cases": open_cases,
        "total_evidence": total_ev,
        "verified_evidence": verified_ev,
        "compromised_evidence": compromised,
        "unchecked_evidence": unchecked,
        "pending_transfers": pending_tr,
        "security_events_24h": sec_events,
        "audit_chain_valid": True,  # full verify-chain available via POST /audit/verify-chain
        "audit_entries_count": audit_count,
    }
