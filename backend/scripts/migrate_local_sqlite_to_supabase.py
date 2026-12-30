"""Safely merge durable records from a local SQLite database into Supabase."""

from __future__ import annotations

import argparse
import asyncio
import json
import sqlite3
import sys
import uuid
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    Date,
    DateTime,
    JSON,
    MetaData,
    String,
    Text,
    Table,
    Uuid,
    UniqueConstraint,
    insert,
    inspect,
    select,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import Connection, URL, make_url
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import create_async_engine


GENESIS_HASH = "0" * 64
SOURCE_TABLES = {"users", "cases", "audit_logs", "otp_verifications"}
IGNORED_TABLES = {"alembic_version", "sqlite_sequence"}
ARCHIVE_TABLE_NAME = "legacy_audit_archive"


class MigrationError(Exception):
    """A sanitized, actionable migration preflight or data error."""


class DatabaseSettings(BaseSettings):
    DATABASE_URL_DIRECT: str
    model_config = SettingsConfigDict(
        env_file=None,
        extra="ignore",
        hide_input_in_errors=True,
        env_ignore_empty=True,
    )


def audit_chain_links(rows: list[dict[str, Any]]) -> list[bool]:
    """Report row-to-row hash links without claiming cryptographic verification."""
    expected_previous = GENESIS_HASH
    linked: list[bool] = []
    for row in rows:
        linked.append(row["previous_hash"] == expected_previous)
        expected_previous = row["current_hash"]
    return linked


def legacy_audit_table(metadata: MetaData) -> Table:
    return Table(
        ARCHIVE_TABLE_NAME,
        metadata,
        Column("source_name", String(64), primary_key=True),
        Column("source_id", BigInteger, primary_key=True),
        Column("event_id", Uuid(as_uuid=True), nullable=False),
        Column("actor_id", Uuid(as_uuid=True), nullable=True),
        Column("event_type", String(100), nullable=False),
        Column("target_resource", String(100), nullable=False),
        Column("target_id", Uuid(as_uuid=True), nullable=True),
        Column("metadata_json", JSON().with_variant(JSONB, "postgresql"), nullable=True),
        Column("source_ip", String(45), nullable=False),
        Column("result", String(10), nullable=False),
        Column("timestamp", DateTime(timezone=True), nullable=False),
        Column("previous_hash", String(64), nullable=False),
        Column("current_hash", String(64), nullable=False),
        Column("ed25519_signature", Text, nullable=False),
        Column("chain_linked", Boolean, nullable=False),
        Column(
            "imported_at",
            DateTime(timezone=True),
            nullable=False,
            server_default=text("CURRENT_TIMESTAMP"),
        ),
        UniqueConstraint("source_name", "event_id", name="uq_legacy_audit_source_event"),
    )


def normalize(value: Any, column_type: Any) -> Any:
    if value is None:
        return None
    if isinstance(column_type, Uuid):
        return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))
    if isinstance(column_type, DateTime):
        if isinstance(value, str):
            value = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if not isinstance(value, datetime):
            raise MigrationError("A database timestamp has an unexpected value.")
        if column_type.timezone and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        if not column_type.timezone and value.tzinfo is not None:
            return value.astimezone(timezone.utc).replace(tzinfo=None)
        return value
    if isinstance(column_type, Date):
        if isinstance(value, datetime):
            return value.date()
        return value if isinstance(value, date) else date.fromisoformat(str(value))
    if isinstance(column_type, (JSON, JSONB)) and isinstance(value, str):
        return json.loads(value)
    if isinstance(column_type, Boolean):
        return bool(value)
    return value


def normalize_row(row: dict[str, Any], table: Table) -> dict[str, Any]:
    unknown = [key for key, value in row.items() if key not in table.c and value is not None]
    if unknown:
        raise MigrationError(
            f"Source schema has {len(unknown)} populated column(s) absent from target "
            f"table '{table.name}'; no data was written."
        )
    return {
        key: normalize(value, table.c[key].type)
        for key, value in row.items()
        if key in table.c
    }


def ensure_insertable(row: dict[str, Any], table: Table) -> None:
    missing = [
        column.name
        for column in table.columns
        if column.name not in row
        and not column.nullable
        and column.server_default is None
        and not column.autoincrement
        and not column.primary_key
    ]
    if missing:
        raise MigrationError(
            f"Target table '{table.name}' requires {len(missing)} field(s) "
            "not supplied by the source; no data was written."
        )


def duplicate_value_count(rows: list[dict[str, Any]], keys: tuple[str, ...]) -> int:
    duplicates = 0
    for key in keys:
        values = [row.get(key) for row in rows if row.get(key) is not None]
        duplicates += len(values) - len(set(values))
    return duplicates


def read_source(path: Path) -> tuple[sqlite3.Connection, dict[str, int], dict[str, list[dict[str, Any]]]]:
    if not path.is_file():
        raise MigrationError("The specified SQLite source file does not exist.")
    connection = sqlite3.connect(
        f"file:{path.resolve().as_posix()}?mode=ro",
        uri=True,
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA query_only = ON")

    table_names = {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        )
    }
    required = {"users", "cases", "audit_logs", "otp_verifications"}
    missing = required - table_names
    if missing:
        connection.close()
        raise MigrationError(
            f"SQLite source is missing {len(missing)} expected table(s); no data was written."
        )

    try:
        counts = {
            name: int(
                connection.execute(
                    f'SELECT COUNT(*) FROM "{name.replace(chr(34), chr(34) * 2)}"'
                ).fetchone()[0]
            )
            for name in sorted(table_names)
        }
        unsupported = [
            name
            for name, count in counts.items()
            if count and name not in SOURCE_TABLES and name not in IGNORED_TABLES
        ]
        if unsupported:
            raise MigrationError(
                f"Source contains records in {len(unsupported)} unsupported table(s); "
                "nothing was migrated."
            )

        rows = {
            name: [
                dict(row)
                for row in connection.execute(f'SELECT * FROM "{name}" ORDER BY 1')
            ]
            for name in ("users", "cases", "audit_logs")
        }
    except (MigrationError, sqlite3.Error):
        connection.close()
        raise
    return connection, counts, rows


def check_project(url: URL, expected_ref: str) -> None:
    host = url.host or ""
    if not host:
        raise MigrationError(
            "DATABASE_URL_DIRECT is empty or has no parseable hostname; "
            "verify the configured direct PostgreSQL URL."
        )
    actual_ref = None
    if host.endswith(".supabase.co"):
        labels = host.split(".")
        actual_ref = labels[1] if len(labels) > 3 and labels[0] == "db" else labels[0]
    elif host.endswith(".pooler.supabase.com"):
        username = url.username or ""
        if username.startswith("postgres."):
            actual_ref = username.partition(".")[2]
    if actual_ref != expected_ref:
        raise MigrationError(
            "DATABASE_URL_DIRECT does not identify the expected Supabase project; "
            "verify the target URL and project reference."
        )


def backup_source(connection: sqlite3.Connection, path: Path) -> Path:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_path = path.with_name(f"{path.stem}.pre-supabase-{timestamp}{path.suffix}")
    if backup_path.exists():
        raise MigrationError("The proposed SQLite backup filename already exists.")
    with sqlite3.connect(backup_path) as backup:
        connection.backup(backup)
    return backup_path


def index_rows(rows: list[dict[str, Any]], key: str) -> dict[Any, dict[str, Any]]:
    indexed: dict[Any, dict[str, Any]] = {}
    for row in rows:
        value = row.get(key)
        if value is not None:
            if value in indexed:
                raise MigrationError(
                    f"Target has duplicate values for '{key}'; no data was written."
                )
            indexed[value] = row
    return indexed


def plan_users(
    source_rows: list[dict[str, Any]],
    target_rows: list[dict[str, Any]],
    target_table: Table,
) -> tuple[dict[uuid.UUID, uuid.UUID], list[dict[str, Any]], int]:
    source = [normalize_row(row, target_table) for row in source_rows]
    if duplicate_value_count(source, ("id", "username", "email", "mobile_number")):
        raise MigrationError(
            "SQLite source has duplicate user identifiers; no data was written."
        )

    target_by_id = index_rows(target_rows, "id")
    target_indexes = {
        key: index_rows(target_rows, key)
        for key in ("username", "email", "mobile_number")
    }
    mapping: dict[uuid.UUID, uuid.UUID] = {}
    inserts: list[dict[str, Any]] = []
    credential_differences = 0

    for row in source:
        source_id = row["id"]
        candidates = set()
        if source_id in target_by_id:
            candidates.add(source_id)
        for key, index in target_indexes.items():
            if row.get(key) is not None and row[key] in index:
                candidates.add(index[row[key]]["id"])

        if len(candidates) > 1:
            raise MigrationError(
                "A source user matches multiple production accounts; no data was written."
            )
        if candidates:
            target_id = candidates.pop()
            existing = target_by_id[target_id]
            if row.get("username") != existing.get("username") or row.get("email") != existing.get("email"):
                raise MigrationError(
                    "A production account conflicts with a source username or email; "
                    "no data was written."
                )
            mapping[source_id] = target_id
            if row.get("password_hash") != existing.get("password_hash"):
                credential_differences += 1
        else:
            mapping[source_id] = source_id
            inserts.append(row)

    return mapping, inserts, credential_differences


def plan_cases(
    source_rows: list[dict[str, Any]],
    target_rows: list[dict[str, Any]],
    target_table: Table,
    user_mapping: dict[uuid.UUID, uuid.UUID],
) -> tuple[dict[uuid.UUID, uuid.UUID], list[dict[str, Any]]]:
    source = [normalize_row(row, target_table) for row in source_rows]
    if duplicate_value_count(source, ("id", "case_reference")):
        raise MigrationError("SQLite source has duplicate case identifiers; no data was written.")

    target_by_id = index_rows(target_rows, "id")
    target_by_reference = index_rows(target_rows, "case_reference")
    mapping: dict[uuid.UUID, uuid.UUID] = {}
    inserts: list[dict[str, Any]] = []

    for row in source:
        source_id = row["id"]
        row["created_by"] = user_mapping.get(row["created_by"])
        if row["created_by"] is None:
            raise MigrationError(
                "A case creator could not be mapped to a production user; no data was written."
            )

        candidates = set()
        if source_id in target_by_id:
            candidates.add(source_id)
        if row["case_reference"] in target_by_reference:
            candidates.add(target_by_reference[row["case_reference"]]["id"])
        if len(candidates) > 1:
            raise MigrationError(
                "A source case matches multiple production cases; no data was written."
            )
        if candidates:
            target_id = candidates.pop()
            existing = target_by_id.get(target_id)
            if existing is None:
                existing = target_by_reference[row["case_reference"]]
            fields = ("case_reference", "title", "description", "category", "status", "created_by")
            if any(row.get(field) != existing.get(field) for field in fields):
                raise MigrationError(
                    "A production case conflicts with source case data; no data was written."
                )
            mapping[source_id] = target_id
        else:
            mapping[source_id] = source_id
            inserts.append(row)

    return mapping, inserts


def prepare_users(
    inserts: list[dict[str, Any]],
    target_rows: list[dict[str, Any]],
    target_table: Table,
    user_mapping: dict[uuid.UUID, uuid.UUID],
) -> list[dict[str, Any]]:
    if "created_by_admin_id" not in target_table.c:
        for row in inserts:
            ensure_insertable(row, target_table)
        return inserts

    admins = [
        (str(row.get("created_at") or ""), row["id"])
        for row in target_rows
        if row.get("role") == "admin"
    ]
    admins.extend(
        (str(row.get("created_at") or ""), row["id"])
        for row in inserts
        if row.get("role") == "admin"
    )
    owner_id = min(admins)[1] if admins else None

    prepared = []
    for row in inserts:
        row = dict(row)
        if row.get("role") == "admin":
            row["created_by_admin_id"] = None
        else:
            source_owner = row.get("created_by_admin_id")
            row["created_by_admin_id"] = (
                user_mapping.get(source_owner, owner_id) if source_owner else owner_id
            )
            if row["created_by_admin_id"] is None:
                raise MigrationError(
                    "Imported non-admin users require an admin owner; no data was written."
                )
        ensure_insertable(row, target_table)
        prepared.append(row)
    return sorted(prepared, key=lambda row: row.get("role") != "admin")


def audit_archive_payload(
    source_row: dict[str, Any],
    source_name: str,
    linked: bool,
    archive_table: Table,
) -> dict[str, Any]:
    payload = {
        "source_name": source_name,
        "source_id": source_row["id"],
        "event_id": source_row["event_id"],
        "actor_id": source_row["actor_id"],
        "event_type": source_row["event_type"],
        "target_resource": source_row["target_resource"],
        "target_id": source_row["target_id"],
        "metadata_json": source_row["metadata_json"],
        "source_ip": source_row["source_ip"],
        "result": source_row["result"],
        "timestamp": source_row["timestamp"],
        "previous_hash": source_row["previous_hash"],
        "current_hash": source_row["current_hash"],
        "ed25519_signature": source_row["ed25519_signature"],
        "chain_linked": linked,
    }
    return normalize_row(payload, archive_table)


def audit_archive_plan(
    connection: Connection,
    source_rows: list[dict[str, Any]],
    source_name: str,
    create_table: bool,
) -> tuple[Table, list[dict[str, Any]], int]:
    metadata = MetaData()
    archive = legacy_audit_table(metadata)
    table_exists = inspect(connection).has_table(ARCHIVE_TABLE_NAME)

    if table_exists:
        archive = Table(ARCHIVE_TABLE_NAME, metadata, autoload_with=connection)
        expected = set(legacy_audit_table(MetaData()).c.keys()) - {"imported_at"}
        if not expected.issubset(archive.c.keys()):
            raise MigrationError(
                "The existing legacy audit archive has an incompatible schema."
            )
    elif create_table:
        archive.create(connection)

    chain_links = audit_chain_links(source_rows)
    payloads = [
        audit_archive_payload(row, source_name, linked, archive)
        for row, linked in zip(source_rows, chain_links)
    ]
    existing_rows = []
    if table_exists or create_table:
        existing_rows = [
            dict(row)
            for row in connection.execute(
                select(archive).where(archive.c.source_name == source_name)
            ).mappings()
        ]
    existing = {row["source_id"]: row for row in existing_rows}
    if len(existing) != len(existing_rows):
        raise MigrationError("The audit archive contains duplicate source IDs.")

    pending: list[dict[str, Any]] = []
    existing_count = 0
    for payload in payloads:
        old = existing.get(payload["source_id"])
        if old is None:
            pending.append(payload)
            continue
        old = {
            key: normalize(old.get(key), archive.c[key].type)
            for key in payload
        }
        if any(old.get(key) != value for key, value in payload.items()):
            raise MigrationError(
                "A previously archived audit row differs from the source; no data was written."
            )
        existing_count += 1

    if len(existing_rows) != existing_count:
        raise MigrationError(
            "The archived source has rows not present in the current SQLite file."
        )

    return archive, pending, existing_count


def table_rows(connection: Connection, table: Table) -> list[dict[str, Any]]:
    return [dict(row) for row in connection.execute(select(table)).mappings()]


def perform_migration(
    connection: Connection,
    source_path: Path,
    source_name: str,
    apply: bool,
) -> dict[str, Any]:
    source_connection, source_counts, source_rows = read_source(source_path)
    try:
        metadata = MetaData()
        target_tables = set(inspect(connection).get_table_names())
        required_target = {"users", "cases", "audit_logs"}
        if not required_target.issubset(target_tables):
            raise MigrationError(
                "Target database is missing required application tables; no data was written."
            )
        users_table = Table("users", metadata, autoload_with=connection)
        cases_table = Table("cases", metadata, autoload_with=connection)

        target_users = table_rows(connection, users_table)
        target_cases = table_rows(connection, cases_table)
        if duplicate_value_count(source_rows["users"], ("id", "username", "email", "mobile_number")):
            raise MigrationError("SQLite source has duplicate user identifiers; no data was written.")

        user_mapping, user_inserts, credential_differences = plan_users(
            source_rows["users"], target_users, users_table
        )
        prepared_users = prepare_users(
            user_inserts, target_users, users_table, user_mapping
        )
        case_mapping, case_inserts = plan_cases(
            source_rows["cases"], target_cases, cases_table, user_mapping
        )
        archive, archive_inserts, archived_count = audit_archive_plan(
            connection,
            source_rows["audit_logs"],
            source_name,
            create_table=apply,
        )
        # Validate all row shapes before performing any inserts.
        for row in case_inserts:
            ensure_insertable(row, cases_table)

        report = {
            "source_counts": source_counts,
            "users_inserted": len(prepared_users),
            "users_mapped": len(user_mapping) - len(prepared_users),
            "cases_inserted": len(case_inserts),
            "cases_mapped": len(case_mapping) - len(case_inserts),
            "audit_archived_new": len(archive_inserts),
            "audit_archived_existing": archived_count,
            "audit_chain_linked": sum(audit_chain_links(source_rows["audit_logs"])),
            "audit_chain_rows": len(source_rows["audit_logs"]),
            "credential_differences": credential_differences,
            "otp_rows_excluded": source_counts.get("otp_verifications", 0),
        }
        if not apply:
            return report

        backup_path = backup_source(source_connection, source_path)
        if prepared_users:
            connection.execute(insert(users_table), prepared_users)
        if case_inserts:
            connection.execute(insert(cases_table), case_inserts)
        if archive_inserts:
            connection.execute(insert(archive), archive_inserts)
        report["backup_file"] = backup_path.name
        return report
    finally:
        source_connection.close()


async def migrate(args: argparse.Namespace) -> dict[str, Any]:
    settings = DatabaseSettings(_env_file=args.env_file)
    target_url = make_url(settings.DATABASE_URL_DIRECT)
    check_project(target_url, args.expected_project_ref)
    if target_url.drivername in ("postgres", "postgresql"):
        target_url = target_url.set(drivername="postgresql+asyncpg")
    if target_url.drivername != "postgresql+asyncpg":
        raise MigrationError("DATABASE_URL_DIRECT must use a PostgreSQL asyncpg URL.")

    engine = create_async_engine(target_url, echo=False)
    try:
        async with engine.begin() as connection:
            return await connection.run_sync(
                perform_migration,
                args.source,
                args.source_name,
                args.apply,
            )
    finally:
        await engine.dispose()


def print_report(report: dict[str, Any], apply: bool) -> None:
    counts = report["source_counts"]
    print("Source inventory:")
    for table, count in counts.items():
        if table not in IGNORED_TABLES:
            print(f"  {table}: {count}")
    print("Migration plan:")
    for key in (
        "users_inserted",
        "users_mapped",
        "cases_inserted",
        "cases_mapped",
        "audit_archived_new",
        "audit_archived_existing",
        "credential_differences",
    ):
        print(f"  {key}: {report[key]}")
    print(
        "  audit_chain_linked: "
        f"{report['audit_chain_linked']}/{report['audit_chain_rows']} "
        "(link continuity only; signatures not cryptographically verified)"
    )
    print(f"  otp_rows_excluded: {report['otp_rows_excluded']}")
    print("Result: committed." if apply else "Result: dry run; no database rows were written.")
    if "backup_file" in report:
        print(f"SQLite backup created: {report['backup_file']}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Path to the SQLite source database")
    parser.add_argument(
        "--source-name",
        default="provenance_dev",
        help="Stable archive label (not a filesystem path)",
    )
    parser.add_argument(
        "--expected-project-ref",
        required=True,
        help="Supabase project reference used to guard against a wrong target",
    )
    parser.add_argument(
        "--env-file",
        type=Path,
        help="Optional env file containing DATABASE_URL_DIRECT; environment takes precedence",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Commit the merge; without this flag the script only performs a dry run",
    )
    args = parser.parse_args()
    args.source = args.source.resolve()
    if args.env_file is not None:
        args.env_file = args.env_file.resolve()
    if not args.source_name or len(args.source_name) > 64:
        parser.error("--source-name must contain 1 to 64 characters")
    return args


def main() -> int:
    args = parse_args()
    try:
        report = asyncio.run(migrate(args))
    except MigrationError as error:
        print(f"Migration stopped: {error}", file=sys.stderr)
        return 2
    except ValidationError:
        print(
            "DATABASE_URL_DIRECT is unavailable or invalid; set it in the environment "
            "or provide a valid --env-file.",
            file=sys.stderr,
        )
        return 2
    except SQLAlchemyError as error:
        print(
            f"Database operation failed ({type(error).__name__}); "
            "the transaction was rolled back and sensitive details were withheld.",
            file=sys.stderr,
        )
        return 1
    except (OSError, sqlite3.Error, ValueError) as error:
        print(
            f"Migration failed ({type(error).__name__}); no successful commit was reported.",
            file=sys.stderr,
        )
        return 1
    print_report(report, args.apply)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
