from collections.abc import AsyncGenerator
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    AsyncSession,
    async_sessionmaker,
)
from sqlalchemy.pool import NullPool
from sqlalchemy.orm import DeclarativeBase
from app.config import settings

# NullPool: every request gets a fresh connection, returned immediately after.
# This is the correct pool strategy for Supabase's PgBouncer in transaction mode.
# pool_pre_ping causes DuplicatePreparedStatementError with PgBouncer — NullPool avoids it entirely.
_pool_cls = NullPool if settings.is_postgresql else None

_engine_kwargs = {
    "echo": settings.is_development,
}

if settings.is_postgresql:
    _engine_kwargs["poolclass"] = NullPool
else:
    _engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_async_engine(
    settings.DATABASE_URL_POOLER,
    **_engine_kwargs,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    expire_on_commit=False,
    class_=AsyncSession,
)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency.
    Yields an AsyncSession, commits on success, rolls back on exception.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
