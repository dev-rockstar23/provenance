"""
Alembic async env.py for SQLAlchemy 2.x + asyncpg (Supabase).

Migration rules:
- Always use DATABASE_URL_DIRECT (port 5432) — NOT the pooler
- PgBouncer (port 6543) does NOT support DDL operations
- render_as_batch=True supports SQLite ALTER TABLE (useful for local dev/tests)
"""
import asyncio
import os
import sys
from logging.config import fileConfig

from alembic import context
from sqlalchemy.ext.asyncio import async_engine_from_config
from sqlalchemy import pool

# Put app on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import all models so autogenerate finds every table
from app import models  # noqa: F401
from app.db import Base

# Alembic Config object
config = context.config

# Logger
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def get_url() -> str:
    """
    Use DATABASE_URL_DIRECT for migrations.
    Falls back to DATABASE_URL_POOLER if DIRECT is not set (dev fallback).
    """
    from app.config import settings
    url = settings.DATABASE_URL_DIRECT
    # asyncpg driver for PostgreSQL, aiosqlite for SQLite
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return url


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode (generates SQL without connecting)."""
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Run migrations using an async engine (required for asyncpg)."""
    cfg = config.get_section(config.config_ini_section) or {}
    cfg["sqlalchemy.url"] = get_url()

    connectable = async_engine_from_config(
        cfg,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
