"""
Security monitoring endpoint.
Surfaces audit log entries that represent security-relevant events
(auth failures, integrity failures, permission violations, suspicious access).
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models.audit import AuditLog
from app.models.user import User
from app.security.rbac import require_role

router = APIRouter(prefix="/security", tags=["Security Monitoring"])

# Event types that constitute security events
SECURITY_EVENT_TYPES = [
    "AUTH_LOGIN_FAILURE",
    "AUTH_OTP_VERIFY_FAILURE",
    "AUTH_OTP_REQUEST_FAILURE",
    "INTEGRITY_CHECK_FAILED",
    "PERMISSION_DENIED",
    "CUSTODY_TRANSFER_REJECTED",
]

SEVERITY_MAP = {
    "AUTH_LOGIN_FAILURE":        "MEDIUM",
    "AUTH_OTP_VERIFY_FAILURE":   "MEDIUM",
    "AUTH_OTP_REQUEST_FAILURE":  "LOW",
    "INTEGRITY_CHECK_FAILED":    "HIGH",
    "PERMISSION_DENIED":         "HIGH",
    "CUSTODY_TRANSFER_REJECTED": "LOW",
}


@router.get("/events")
async def list_security_events(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    severity: str | None = Query(None),
    event_type: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    """Return security-relevant audit events, optionally filtered by severity or type."""

    q = select(AuditLog).where(
        or_(*[AuditLog.event_type == t for t in SECURITY_EVENT_TYPES])
    )

    if event_type and event_type not in ("undefined", "null", ""):
        q = q.where(AuditLog.event_type == event_type)

    total_q = select(func.count()).select_from(q.subquery())
    total = (await db.execute(total_q)).scalar_one()

    q = q.order_by(AuditLog.timestamp.desc()).offset((page - 1) * page_size).limit(page_size)
    logs = (await db.execute(q)).scalars().all()

    for log in logs:
        await db.refresh(log, ["actor"])

    items = []
    for log in logs:
        sev = SEVERITY_MAP.get(log.event_type, "INFO")
        # Filter by severity if requested
        if severity and severity not in ("undefined", "null", "") and sev != severity:
            continue
        items.append({
            "id": str(log.event_id),
            "event_type": log.event_type,
            "severity": sev,
            "actor_id": str(log.actor_id) if log.actor_id else None,
            "actor_username": log.actor.username if log.actor else None,
            "source_ip": log.source_ip,
            "description": _describe(log),
            "timestamp": log.timestamp.isoformat(),
            "metadata": log.metadata_json,
        })

    return {
        "items": items,
        "total": len(items),
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, -(-total // page_size)),
    }


@router.get("/summary")
async def security_summary(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    """Quick counts for the security monitoring dashboard."""
    from datetime import datetime, timedelta, timezone
    since = datetime.now(timezone.utc) - timedelta(hours=24)

    counts = {}
    for event_type in SECURITY_EVENT_TYPES:
        result = await db.execute(
            select(func.count(AuditLog.id)).where(
                AuditLog.event_type == event_type,
                AuditLog.timestamp >= since,
            )
        )
        counts[event_type] = result.scalar_one()

    return {
        "last_24h": counts,
        "total_security_events_24h": sum(counts.values()),
    }


def _describe(log: AuditLog) -> str:
    actor = log.actor.username if log.actor else "unknown"
    ip = log.source_ip
    meta = log.metadata_json or {}

    if log.event_type == "AUTH_LOGIN_FAILURE":
        attempts = meta.get("attempts", "")
        return f"Failed login attempt from {ip} for user '{actor}'" + (f" ({attempts} attempts)" if attempts else "")
    if log.event_type == "AUTH_OTP_VERIFY_FAILURE":
        reason = meta.get("reason", "")
        return f"OTP verification failed for admin '{actor}' from {ip}" + (f" — {reason}" if reason else "")
    if log.event_type == "AUTH_OTP_REQUEST_FAILURE":
        return f"OTP request for unregistered mobile from {ip}"
    if log.event_type == "INTEGRITY_CHECK_FAILED":
        return f"Evidence integrity mismatch detected by '{actor}' from {ip}"
    if log.event_type == "PERMISSION_DENIED":
        return f"Permission denied for '{actor}' from {ip}"
    if log.event_type == "CUSTODY_TRANSFER_REJECTED":
        return f"Custody transfer rejected by '{actor}'"
    return f"{log.event_type} by '{actor}' from {ip}"
