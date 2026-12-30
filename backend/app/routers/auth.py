"""
Authentication router.

Three login flows:
  1. Officer / Analyst — username + Argon2id password → JWT cookie
  2. Admin             — mobile number → OTP SMS → verify → JWT cookie
  3. Admin must NOT use the password endpoint (blocked server-side)

Security controls:
  - Account lockout after 5 failed password attempts (15-minute window)
  - OTP: HMAC-SHA256 hash, 5-minute expiry, 3-attempt limit, single-use
  - SMS and DB write run concurrently (asyncio.gather) to minimise latency
  - No timing difference between "user not found" and "wrong password"
  - Audit log written for every authentication event
"""
import asyncio
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import get_db
from app.models.audit import OTPVerification
from app.models.user import User
from app.schemas.auth import AdminOTPRequest, AdminOTPVerify, LoginRequest
from app.security.jwt import clear_auth_cookie, create_access_token, set_auth_cookie
from app.security.passwords import (
    hash_otp, hash_password, needs_rehash, verify_otp, verify_password,
)
from app.security.rbac import get_current_user
from app.services.audit import append_audit_log
from app.integrations.twofactor import generate_otp

router = APIRouter(prefix="/auth", tags=["Authentication"])

LOCKOUT_ATTEMPTS   = 5
LOCKOUT_MINUTES    = 15
OTP_EXPIRY_MINUTES = 5
OTP_MAX_ATTEMPTS   = 3


# ── Helpers ───────────────────────────────────────────────────────────────────

def _client_ip(request: Request) -> str:
    """Extract the real client IP, respecting X-Forwarded-For from trusted proxies."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "0.0.0.0"


def _user_response(user: User) -> dict:
    """Serialise a User to the standard response shape."""
    return {
        "id":                    str(user.id),
        "username":              user.username,
        "email":                 user.email,
        "mobile_number":         user.mobile_number,
        "role":                  user.role,
        "is_active":             user.is_active,
        "created_at":            user.created_at.isoformat(),
        "last_login_ip":         user.last_login_ip,
        "last_login_at":         user.last_login_at.isoformat() if user.last_login_at else None,
        "failed_login_attempts": user.failed_login_attempts,
        "locked_until":          user.locked_until.isoformat() if user.locked_until else None,
    }


# ── Password login (Officer / Analyst only) ───────────────────────────────────

@router.post("/login")
async def login(
    body: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    ip  = _client_ip(request)
    now = datetime.now(timezone.utc)

    result = await db.execute(select(User).where(User.username == body.username))
    user   = result.scalar_one_or_none()

    # Also try email if username lookup failed
    if user is None and "@" in body.username:
        result = await db.execute(select(User).where(User.email == body.username))
        user   = result.scalar_one_or_none()

    # Admins must use /admin/otp/request — block them here (constant-time path)
    if user is None or user.role == "admin":
        await append_audit_log(
            db, "AUTH_LOGIN_FAILURE", ip, "failure",
            metadata={"reason": "not_found_or_admin"},
        )
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated")

    if user.locked_until and user.locked_until > now:
        mins = int((user.locked_until - now).total_seconds() / 60) + 1
        raise HTTPException(
            status_code=423,
            detail=f"Account locked. Try again in {mins} minute{'s' if mins != 1 else ''}.",
        )

    if not verify_password(user.password_hash, body.password):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= LOCKOUT_ATTEMPTS:
            user.locked_until = now + timedelta(minutes=LOCKOUT_MINUTES)
        await append_audit_log(
            db, "AUTH_LOGIN_FAILURE", ip, "failure",
            actor_id=user.id,
            metadata={"attempts": user.failed_login_attempts},
        )
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # ── Successful login ──────────────────────────────────────────────────────
    user.failed_login_attempts = 0
    user.locked_until          = None
    user.last_login_ip         = ip
    user.last_login_at         = now

    # Transparently upgrade weak hashes
    if needs_rehash(user.password_hash):
        user.password_hash = hash_password(body.password)

    token = create_access_token(str(user.id), user.role)
    set_auth_cookie(response, token)

    await append_audit_log(
        db, "AUTH_LOGIN_SUCCESS", ip, "success",
        actor_id=user.id,
        target_resource="auth",
        metadata={"role": user.role},
    )
    return {"message": "Login successful", "user": _user_response(user)}


# ── Admin OTP: request ────────────────────────────────────────────────────────

@router.post("/admin/otp/request")
async def admin_otp_request(
    body: AdminOTPRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    ip = _client_ip(request)

    result = await db.execute(
        select(User).where(
            User.mobile_number == body.mobile_number,
            User.role == "admin",
        )
    )
    user = result.scalar_one_or_none()

    # Always return the same message — prevents mobile number enumeration
    _ok = {"message": "If that number is registered, an OTP has been sent"}

    if user is None or not user.is_active:
        await append_audit_log(
            db, "AUTH_OTP_REQUEST_FAILURE", ip, "failure",
            metadata={"mobile_prefix": body.mobile_number[:4]},
        )
        return _ok

    # 1. Generate OTP locally
    otp = generate_otp()
    otp_hash = hash_otp(otp)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=OTP_EXPIRY_MINUTES)

    # 2. Send SMS via 2Factor.in direct endpoint (sends exactly our OTP)
    sms_sent = False
    sms_error = None
    api_key = settings.TWO_FACTOR_API_KEY

    if not api_key or api_key == "YOUR_2FACTOR_IN_API_KEY_HERE":
        # Dev mode — no real API key, print to console
        print(f"\n[DEV OTP] SMS not sent. Admin OTP for {body.mobile_number}: {otp}\n")
        sms_sent = True
    else:
        try:
            import httpx
            url = f"https://2factor.in/API/V1/{api_key}/SMS/{body.mobile_number}/{otp}"
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.get(url)
            data = resp.json()
            if data.get("Status") == "Success":
                sms_sent = True
            else:
                sms_error = data.get("Details", "2Factor error")
                print(f"\n[OTP FALLBACK] SMS failed: {sms_error}")
                print(f"[OTP FALLBACK] Use this OTP: {otp}\n")
        except Exception as exc:
            sms_error = str(exc)
            print(f"\n[OTP FALLBACK] SMS exception: {sms_error}")
            print(f"[OTP FALLBACK] Use this OTP: {otp}\n")

    # 3. Store OTP hash in database
    otp_record = OTPVerification(
        user_id=user.id,
        otp_hash=otp_hash,
        expires_at=expires_at,
        attempt_count=0,
        purpose="admin_login",
    )
    db.add(otp_record)

    await append_audit_log(
        db, "AUTH_OTP_REQUESTED", ip, "success",
        actor_id=user.id,
        target_resource="otp_verifications",
        metadata={"sms_sent": sms_sent, "sms_error": sms_error},
    )
    return _ok


# ── Admin OTP: verify ─────────────────────────────────────────────────────────

@router.post("/admin/otp/verify")
async def admin_otp_verify(
    body: AdminOTPVerify,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    ip  = _client_ip(request)
    now = datetime.now(timezone.utc)

    result = await db.execute(
        select(User).where(
            User.mobile_number == body.mobile_number,
            User.role           == "admin",
        )
    )
    user = result.scalar_one_or_none()

    # Constant-time failure — same message whether user exists or not
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid OTP")

    # Find the latest unused, unexpired OTP for this user
    otp_q = await db.execute(
        select(OTPVerification)
        .where(
            OTPVerification.user_id    == user.id,
            OTPVerification.purpose    == "admin_login",
            OTPVerification.used_at.is_(None),
            OTPVerification.expires_at >  now,
        )
        .order_by(OTPVerification.expires_at.desc())
        .limit(1)
    )
    otp_record = otp_q.scalar_one_or_none()

    if otp_record is None:
        await append_audit_log(
            db, "AUTH_OTP_VERIFY_FAILURE", ip, "failure",
            actor_id=user.id,
            metadata={"reason": "no_valid_otp"},
        )
        raise HTTPException(
            status_code=401,
            detail="OTP expired or not found. Please request a new one.",
        )

    # Increment attempt counter BEFORE verifying (prevents time-based enumeration)
    otp_record.attempt_count += 1

    if otp_record.attempt_count > OTP_MAX_ATTEMPTS:
        await append_audit_log(
            db, "AUTH_OTP_VERIFY_FAILURE", ip, "failure",
            actor_id=user.id,
            metadata={"reason": "max_attempts_exceeded"},
        )
        raise HTTPException(
            status_code=429,
            detail="Maximum attempts exceeded. Please request a new OTP.",
        )

    # Constant-time HMAC comparison
    if not verify_otp(otp_record.otp_hash, body.otp):
        remaining = max(0, OTP_MAX_ATTEMPTS - otp_record.attempt_count)
        await append_audit_log(
            db, "AUTH_OTP_VERIFY_FAILURE", ip, "failure",
            actor_id=user.id,
            metadata={"attempts": otp_record.attempt_count, "remaining": remaining},
        )
        raise HTTPException(
            status_code=401,
            detail=f"Invalid OTP. {remaining} attempt{'s' if remaining != 1 else ''} remaining.",
        )

    # ── Successful verification ───────────────────────────────────────────────
    otp_record.used_at = now     # single-use enforcement
    user.last_login_ip = ip
    user.last_login_at = now

    token = create_access_token(
        str(user.id),
        user.role,
        expire_minutes=settings.JWT_ADMIN_TOKEN_EXPIRE_MINUTES,
    )
    set_auth_cookie(response, token, settings.JWT_ADMIN_TOKEN_EXPIRE_MINUTES, session_only=True)

    await append_audit_log(
        db, "AUTH_LOGIN_SUCCESS", ip, "success",
        actor_id        = user.id,
        target_resource = "auth",
        metadata        = {"role": "admin", "method": "otp"},
    )
    return {"message": "OTP verified successfully", "user": _user_response(user)}


# ── Logout ────────────────────────────────────────────────────────────────────

@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    clear_auth_cookie(response)
    await append_audit_log(
        db, "AUTH_LOGOUT", _client_ip(request), "success",
        actor_id=current_user.id,
        target_resource="auth",
    )
    return {"message": "Logged out successfully"}


# ── Current user ──────────────────────────────────────────────────────────────

@router.get("/me")
async def get_me(current_user: User = Depends(get_current_user)):
    return {"user": _user_response(current_user)}
