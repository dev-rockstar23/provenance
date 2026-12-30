"""Admin user management endpoints — all require role=admin."""
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models.user import User
from app.schemas.user import CreateUserRequest, UpdateUserRequest, ResetPasswordRequest
from app.security.passwords import hash_password
from app.security.rbac import require_role
from app.services.audit import append_audit_log

router = APIRouter(prefix="/admin/users", tags=["Admin — Users"])
_admin = Depends(require_role("admin"))


def _user_dict(u: User) -> dict:
    return {
        "id": str(u.id),
        "username": u.username,
        "email": u.email,
        "mobile_number": u.mobile_number,
        "role": u.role,
        "is_active": u.is_active,
        "created_at": u.created_at.isoformat(),
        "last_login_ip": u.last_login_ip,
        "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
        "failed_login_attempts": u.failed_login_attempts,
        "locked_until": u.locked_until.isoformat() if u.locked_until else None,
    }


@router.get("")
async def list_users(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = _admin,
):
    offset = (page - 1) * page_size
    total_res = await db.execute(select(func.count(User.id)))
    total = total_res.scalar_one()
    users_res = await db.execute(
        select(User).order_by(User.created_at.desc()).offset(offset).limit(page_size)
    )
    users = users_res.scalars().all()
    return {
        "items": [_user_dict(u) for u in users],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, -(-total // page_size)),
    }


@router.post("", status_code=201)
async def create_user(
    body: CreateUserRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = _admin,
):
    # Uniqueness checks — return 409 Conflict with clear messages
    existing = await db.execute(select(User).where(User.username == body.username))
    if existing.scalar_one_or_none():
        raise HTTPException(409, "Username already exists")

    existing_email = await db.execute(select(User).where(User.email == body.email))
    if existing_email.scalar_one_or_none():
        raise HTTPException(409, "Email already registered")

    # Mobile number uniqueness check (only if provided)
    if body.mobile_number:
        existing_mobile = await db.execute(
            select(User).where(User.mobile_number == body.mobile_number)
        )
        if existing_mobile.scalar_one_or_none():
            raise HTTPException(
                409,
                "Mobile number already registered to another account. "
                "Mobile numbers must be unique across all users.",
            )

    # Admin role requires a mobile number for OTP authentication
    if body.role == "admin" and not body.mobile_number:
        raise HTTPException(422, "Admin accounts require a mobile number for OTP authentication")

    new_user = User(
        username=body.username,
        email=body.email,
        mobile_number=body.mobile_number if body.mobile_number else None,
        role=body.role,
        password_hash=hash_password(body.password),
        is_active=True,
    )
    db.add(new_user)
    await db.flush()

    ip = request.client.host if request.client else "0.0.0.0"
    await append_audit_log(
        db, "USER_CREATED", ip, "success",
        actor_id=current_user.id,
        target_resource="users",
        target_id=new_user.id,
        metadata={"username": new_user.username, "role": new_user.role},
    )
    return _user_dict(new_user)


@router.patch("/{user_id}/activate")
async def activate_user(
    user_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = _admin,
):
    user = await _get_user_or_404(db, user_id)
    user.is_active = True
    ip = request.client.host if request.client else "0.0.0.0"
    await append_audit_log(db, "USER_ACTIVATED", ip, "success", actor_id=current_user.id, target_id=user.id)
    return _user_dict(user)


@router.patch("/{user_id}/deactivate")
async def deactivate_user(
    user_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = _admin,
):
    user = await _get_user_or_404(db, user_id)
    user.is_active = False
    ip = request.client.host if request.client else "0.0.0.0"
    await append_audit_log(db, "USER_DEACTIVATED", ip, "success", actor_id=current_user.id, target_id=user.id)
    return _user_dict(user)


@router.patch("/{user_id}/unlock")
async def unlock_user(
    user_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = _admin,
):
    user = await _get_user_or_404(db, user_id)
    user.locked_until = None
    user.failed_login_attempts = 0
    ip = request.client.host if request.client else "0.0.0.0"
    await append_audit_log(db, "USER_UNLOCKED", ip, "success", actor_id=current_user.id, target_id=user.id)
    return _user_dict(user)


@router.patch("/{user_id}/reset-password")
async def reset_password(
    user_id: str,
    body: ResetPasswordRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = _admin,
):
    user = await _get_user_or_404(db, user_id)
    user.password_hash = hash_password(body.new_password)
    ip = request.client.host if request.client else "0.0.0.0"
    await append_audit_log(db, "USER_PASSWORD_RESET", ip, "success", actor_id=current_user.id, target_id=user.id)
    return _user_dict(user)


async def _get_user_or_404(db: AsyncSession, user_id: str) -> User:
    try:
        uid = uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(404, "User not found")
    result = await db.execute(select(User).where(User.id == uid))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(404, "User not found")
    return user
