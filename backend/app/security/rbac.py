"""
Role-Based Access Control — FastAPI dependency injection.
Every protected route uses Depends(get_current_user) or Depends(require_role(...)).
The backend is the authoritative security boundary; frontend role checks are UX only.
"""
import uuid
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db import get_db
from app.models.user import User
from app.security.jwt import decode_token, extract_token_from_request


async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Extracts and validates the JWT, then loads the User from the database.
    Raises 401 if no valid token, 403 if account is inactive or locked.
    """
    token = extract_token_from_request(request)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_token(token)  # raises 401 on invalid/expired
    user_id_str: str | None = payload.get("sub")
    if not user_id_str:
        raise HTTPException(status_code=401, detail="Invalid token payload")

    try:
        user_id = uuid.UUID(user_id_str)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid token subject")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated")
    from datetime import datetime, timezone
    if user.locked_until and user.locked_until > datetime.now(timezone.utc):
        raise HTTPException(status_code=423, detail="Account is temporarily locked")

    return user


def require_role(*roles: str):
    """
    Dependency factory that enforces role-based access.

    Usage:
        @router.get("/admin/users", dependencies=[Depends(require_role("admin"))])

    Or as a typed dependency:
        @router.get("/evidence")
        async def list_evidence(current_user: User = Depends(require_role("officer", "analyst", "admin"))):
    """
    async def _checker(
        current_user: User = Depends(get_current_user),
    ) -> User:
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"This action requires one of: {', '.join(roles)}",
            )
        return current_user

    return _checker
