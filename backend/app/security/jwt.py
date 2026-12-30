"""
JWT token creation and validation.
Tokens are delivered as HTTP-only, Secure, SameSite=Strict cookies.
"""
import uuid
from datetime import datetime, timedelta, timezone
from fastapi import Cookie, HTTPException, status, Request
from jose import jwt, JWTError
from app.config import settings


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def create_access_token(
    user_id: str,
    role: str,
    expire_minutes: int | None = None,
) -> str:
    """Create a signed JWT access token."""
    exp = expire_minutes or settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
    payload = {
        "sub":  user_id,
        "role": role,
        "jti":  str(uuid.uuid4()),  # unique token ID (future revocation support)
        "iat":  _now_utc(),
        "exp":  _now_utc() + timedelta(minutes=exp),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    """
    Decode and validate a JWT token.
    Raises HTTPException 401 on any failure.
    """
    try:
        payload = jwt.decode(
            token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM]
        )
        return payload
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def set_auth_cookie(
    response,
    token: str,
    expire_minutes: int | None = None,
    session_only: bool = False,
) -> None:
    """
    Set the JWT as an HTTP-only cookie.
    session_only=True  → no max_age, cookie deleted when browser closes (admin).
    session_only=False → persistent max_age cookie (officer / analyst).
    """
    exp = expire_minutes or settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
    response.set_cookie(
        key="access_token",
        value=token,
        max_age=None if session_only else exp * 60,
        httponly=True,
        secure=not settings.is_development,
        samesite="lax" if settings.is_development else "strict",
        path="/",
    )


def clear_auth_cookie(response) -> None:
    """Clear the auth cookie on logout."""
    response.delete_cookie(
        key="access_token",
        httponly=True,
        secure=not settings.is_development,
        samesite="lax" if settings.is_development else "strict",
        path="/",
    )


def extract_token_from_request(request: Request) -> str | None:
    """
    Extract JWT from either:
    1. HTTP-only cookie (preferred for browser clients)
    2. Authorization: Bearer header (API clients)
    """
    # Cookie first
    token = request.cookies.get("access_token")
    if token:
        return token
    # Fallback to Bearer header
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header[len("Bearer "):]
    return None
