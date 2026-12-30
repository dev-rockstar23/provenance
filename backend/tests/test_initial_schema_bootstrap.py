import os
from pathlib import Path
from runpy import run_path

os.environ["DATABASE_URL_DIRECT"] = "sqlite+aiosqlite:///:memory:"
os.environ["DATABASE_URL_POOLER"] = "sqlite+aiosqlite:///:memory:"
os.environ["JWT_SECRET"] = "test-secret-for-schema-bootstrap"
os.environ["AUDIT_HMAC_KEY"] = "test-hmac-key-for-schema-bootstrap"
os.environ["ED25519_PRIVATE_KEY"] = "PLACEHOLDER"
os.environ["ED25519_PUBLIC_KEY"] = "PLACEHOLDER"
os.environ["AES_ENCRYPTION_KEY"] = "test-aes-key-for-schema-bootstrap"


def test_root_migration_creates_core_tables_for_empty_database() -> None:
    from alembic.operations import Operations
    from alembic.runtime.migration import MigrationContext
    from sqlalchemy import create_engine, inspect

    migration_path = (
        Path(__file__).resolve().parents[1]
        / "alembic"
        / "versions"
        / "20261229_0000_initial_core_schema.py"
    )
    migration = run_path(str(migration_path))
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as connection:
            context = MigrationContext.configure(connection)
            with Operations.context(context):
                migration["upgrade"]()

            tables = set(inspect(connection).get_table_names())
            assert {"users", "cases", "evidence", "evidence_folders"} <= tables
    finally:
        engine.dispose()
