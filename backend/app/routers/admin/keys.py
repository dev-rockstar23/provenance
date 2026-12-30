"""Admin key lifecycle management — all require role=admin."""
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models.key import KeyRecord
from app.models.user import User
from app.schemas.key import CreateKeyRequest, AssignKeyRequest
from app.security.rbac import require_role
from app.services.audit import append_audit_log

router = APIRouter(prefix="/admin/keys", tags=["Admin — Keys"])
_admin = Depends(require_role("admin"))

# Valid status transitions
_TRANSITIONS = {
    "active":   {"assign", "revoke"},
    "assigned": {"rotate", "revoke"},
    "revoked":  {"retire"},
    "retired":  set(),
}


def _key_dict(k: KeyRecord) -> dict:
    return {
        "id": str(k.id),
        "key_uid": k.key_uid,
        "label": k.label,
        "scope": k.scope,
        "version": k.version,
        "status": k.status,
        "assigned_officer": str(k.assigned_officer) if k.assigned_officer else None,
        "assigned_analyst": str(k.assigned_analyst) if k.assigned_analyst else None,
        "assigned_officer_user": {"id": str(k.assigned_officer_user.id), "username": k.assigned_officer_user.username} if k.assigned_officer_user else None,
        "assigned_analyst_user": {"id": str(k.assigned_analyst_user.id), "username": k.assigned_analyst_user.username} if k.assigned_analyst_user else None,
        "created_by": str(k.created_by),
        "created_at": k.created_at.isoformat(),
        "rotated_at": k.rotated_at.isoformat() if k.rotated_at else None,
        "revoked_at": k.revoked_at.isoformat() if k.revoked_at else None,
        "retired_at": k.retired_at.isoformat() if k.retired_at else None,
    }


@router.get("")
async def list_keys(
    db: AsyncSession = Depends(get_db),
    current_user: User = _admin,
):
    result = await db.execute(select(KeyRecord).order_by(KeyRecord.created_at.desc()))
    keys = result.scalars().all()
    for k in keys:
        # Eagerly load relationships
        if k.assigned_officer:
            await db.refresh(k, ["assigned_officer_user"])
        if k.assigned_analyst:
            await db.refresh(k, ["assigned_analyst_user"])
    return {"items": [_key_dict(k) for k in keys], "total": len(keys), "page": 1, "page_size": 100, "total_pages": 1}


@router.post("", status_code=201)
async def create_key(
    body: CreateKeyRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = _admin,
):
    key_uid = f"k-{body.scope}-{uuid.uuid4().hex[:8]}"
    new_key = KeyRecord(
        key_uid=key_uid,
        label=body.label,
        scope=body.scope,
        version=1,
        status="active",
        created_by=current_user.id,
    )
    db.add(new_key)
    await db.flush()
    ip = request.client.host if request.client else "0.0.0.0"
    await append_audit_log(db, "KEY_CREATED", ip, "success", actor_id=current_user.id, target_id=new_key.id, metadata={"key_uid": key_uid, "scope": body.scope})
    return _key_dict(new_key)


@router.post("/{key_uid}/assign")
async def assign_key(
    key_uid: str,
    body: AssignKeyRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = _admin,
):
    key = await _get_key_or_404(db, key_uid)
    _assert_transition(key, "assign")
    if body.officer_id:
        key.assigned_officer = uuid.UUID(body.officer_id)
    if body.analyst_id:
        key.assigned_analyst = uuid.UUID(body.analyst_id)
    key.status = "assigned"
    ip = request.client.host if request.client else "0.0.0.0"
    await append_audit_log(db, "KEY_ASSIGNED", ip, "success", actor_id=current_user.id, target_id=key.id, metadata={"officer_id": body.officer_id, "analyst_id": body.analyst_id})
    return _key_dict(key)


@router.post("/{key_uid}/rotate")
async def rotate_key(
    key_uid: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = _admin,
):
    key = await _get_key_or_404(db, key_uid)
    _assert_transition(key, "rotate")
    key.version += 1
    key.rotated_at = datetime.now(timezone.utc)
    ip = request.client.host if request.client else "0.0.0.0"
    await append_audit_log(db, "KEY_ROTATED", ip, "success", actor_id=current_user.id, target_id=key.id, metadata={"new_version": key.version})
    return _key_dict(key)


@router.post("/{key_uid}/revoke")
async def revoke_key(
    key_uid: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = _admin,
):
    key = await _get_key_or_404(db, key_uid)
    _assert_transition(key, "revoke")
    key.status = "revoked"
    key.revoked_at = datetime.now(timezone.utc)
    ip = request.client.host if request.client else "0.0.0.0"
    await append_audit_log(db, "KEY_REVOKED", ip, "success", actor_id=current_user.id, target_id=key.id)
    return _key_dict(key)


@router.post("/{key_uid}/retire")
async def retire_key(
    key_uid: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = _admin,
):
    key = await _get_key_or_404(db, key_uid)
    _assert_transition(key, "retire")
    key.status = "retired"
    key.retired_at = datetime.now(timezone.utc)
    ip = request.client.host if request.client else "0.0.0.0"
    await append_audit_log(db, "KEY_RETIRED", ip, "success", actor_id=current_user.id, target_id=key.id)
    return _key_dict(key)


async def _get_key_or_404(db: AsyncSession, key_uid: str) -> KeyRecord:
    result = await db.execute(select(KeyRecord).where(KeyRecord.key_uid == key_uid))
    key = result.scalar_one_or_none()
    if not key:
        raise HTTPException(404, "Key not found")
    return key


def _assert_transition(key: KeyRecord, action: str) -> None:
    allowed = _TRANSITIONS.get(key.status, set())
    if action not in allowed:
        raise HTTPException(
            409,
            f"Cannot {action} a key with status '{key.status}'. "
            f"Allowed actions: {', '.join(allowed) or 'none'}",
        )
