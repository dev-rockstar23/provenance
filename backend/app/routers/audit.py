from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models.audit import AuditLog
from app.models.user import User
from app.security.rbac import require_role
from app.services.audit import verify_audit_chain

router = APIRouter(prefix="/audit", tags=["Audit Trail"])
_admin = Depends(require_role("admin"))


def _log_dict(l: AuditLog) -> dict:
    return {
        "id": l.id,
        "event_id": str(l.event_id),
        "actor_id": str(l.actor_id) if l.actor_id else None,
        "event_type": l.event_type,
        "target_resource": l.target_resource,
        "target_id": str(l.target_id) if l.target_id else None,
        "metadata_json": l.metadata_json,
        "source_ip": l.source_ip,
        "result": l.result,
        "timestamp": l.timestamp.isoformat(),
        "previous_hash": l.previous_hash,
        "current_hash": l.current_hash,
        "ed25519_signature": l.ed25519_signature,
        "actor": {"id": str(l.actor.id), "username": l.actor.username, "role": l.actor.role} if l.actor else None,
    }


@router.get("/logs")
async def list_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    event_type: str | None = None,
    result: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = _admin,
):
    q = select(AuditLog)
    if event_type:
        q = q.where(AuditLog.event_type == event_type)
    if result:
        q = q.where(AuditLog.result == result)

    total_res = await db.execute(select(func.count()).select_from(q.subquery()))
    total = total_res.scalar_one()

    q = q.order_by(AuditLog.id.desc()).offset((page - 1) * page_size).limit(page_size)
    logs_res = await db.execute(q)
    logs = logs_res.scalars().all()
    for log in logs:
        await db.refresh(log, ["actor"])

    return {
        "items": [_log_dict(l) for l in logs],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, -(-total // page_size)),
    }


@router.get("/logs/{event_id}")
async def get_log(
    event_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = _admin,
):
    import uuid
    result = await db.execute(
        select(AuditLog).where(AuditLog.event_id == uuid.UUID(event_id))
    )
    log = result.scalar_one_or_none()
    if not log:
        from fastapi import HTTPException
        raise HTTPException(404, "Audit log entry not found")
    await db.refresh(log, ["actor"])
    return _log_dict(log)


@router.post("/verify-chain")
async def verify_chain(
    db: AsyncSession = Depends(get_db),
    current_user: User = _admin,
):
    return await verify_audit_chain(db)
