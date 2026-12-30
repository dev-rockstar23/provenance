import json
import sqlite3
import uuid

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    Uuid,
    create_engine,
    select,
)

from scripts.migrate_local_sqlite_to_supabase import (
    ARCHIVE_TABLE_NAME,
    audit_chain_links,
    perform_migration,
    plan_users,
)


def test_audit_chain_links_marks_genesis_and_contiguous_rows() -> None:
    rows = [
        {"previous_hash": "0" * 64, "current_hash": "a" * 64},
        {"previous_hash": "a" * 64, "current_hash": "b" * 64},
    ]

    assert audit_chain_links(rows) == [True, True]


def test_audit_chain_links_marks_a_discontinuity() -> None:
    rows = [
        {"previous_hash": "0" * 64, "current_hash": "a" * 64},
        {"previous_hash": "x" * 64, "current_hash": "b" * 64},
        {"previous_hash": "b" * 64, "current_hash": "c" * 64},
    ]

    assert audit_chain_links(rows) == [True, False, True]


def test_existing_production_user_is_mapped_without_replacing_password_hash() -> None:
    metadata = MetaData()
    users = Table(
        "users",
        metadata,
        Column("id", Uuid(as_uuid=True), primary_key=True),
        Column("username", String, nullable=False),
        Column("email", String, nullable=False),
        Column("mobile_number", String),
        Column("password_hash", String, nullable=False),
        Column("role", String, nullable=False),
    )
    user_id = uuid.uuid4()
    source = [{
        "id": user_id,
        "username": "officer",
        "email": "officer@example.test",
        "mobile_number": None,
        "password_hash": "source-hash",
        "role": "officer",
    }]
    target = [{
        "id": user_id,
        "username": "officer",
        "email": "officer@example.test",
        "mobile_number": None,
        "password_hash": "production-hash",
        "role": "officer",
    }]

    mapping, inserts, credential_differences = plan_users(source, target, users)

    assert mapping == {user_id: user_id}
    assert inserts == []
    assert credential_differences == 1


def test_merge_copies_users_and_case_and_archives_audit_idempotently(tmp_path) -> None:
    source_path = tmp_path / "legacy.db"
    admin_id = uuid.uuid4()
    officer_id = uuid.uuid4()
    case_id = uuid.uuid4()
    first_event = uuid.uuid4()
    second_event = uuid.uuid4()
    timestamp = "2025-01-02T03:04:05"

    with sqlite3.connect(source_path) as source:
        source.executescript(
            """
            CREATE TABLE users (
                id CHAR(32), username TEXT, email TEXT, mobile_number TEXT,
                password_hash TEXT, role TEXT, is_active BOOLEAN, created_at DATETIME,
                last_login_ip TEXT, last_login_at DATETIME,
                failed_login_attempts INTEGER, locked_until DATETIME
            );
            CREATE TABLE cases (
                id CHAR(32), case_reference TEXT, title TEXT, description TEXT,
                category TEXT, status TEXT, created_by CHAR(32),
                created_at DATETIME, updated_at DATETIME
            );
            CREATE TABLE audit_logs (
                id INTEGER, event_id CHAR(32), actor_id CHAR(32),
                event_type TEXT, target_resource TEXT, target_id CHAR(32),
                metadata_json TEXT, source_ip TEXT, result TEXT,
                timestamp DATETIME, previous_hash TEXT, current_hash TEXT,
                ed25519_signature TEXT
            );
            CREATE TABLE otp_verifications (id CHAR(32));
            CREATE TABLE evidence (id CHAR(32));
            """
        )
        source.executemany(
            "INSERT INTO users VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    admin_id.hex, "admin", "admin@example.test", None, "admin-hash",
                    "admin", 1, timestamp, None, None, 0, None,
                ),
                (
                    officer_id.hex, "officer", "officer@example.test", None, "officer-hash",
                    "officer", 1, timestamp, None, None, 0, None,
                ),
            ],
        )
        source.execute(
            "INSERT INTO cases VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                case_id.hex, "CASE-1", "Test case", None, "forensic", "open",
                officer_id.hex, timestamp, timestamp,
            ),
        )
        source.executemany(
            "INSERT INTO audit_logs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    1, first_event.hex, admin_id.hex, "LOGIN", "user", admin_id.hex,
                    json.dumps({"fixture": True}), "127.0.0.1", "success", timestamp,
                    "0" * 64, "a" * 64, "signature-1",
                ),
                (
                    2, second_event.hex, officer_id.hex, "CASE_CREATED", "case", case_id.hex,
                    None, "127.0.0.1", "success", timestamp,
                    "a" * 64, "b" * 64, "signature-2",
                ),
            ],
        )
        source.execute("INSERT INTO otp_verifications VALUES (?)", (uuid.uuid4().hex,))
        source.commit()

    metadata = MetaData()
    users = Table(
        "users",
        metadata,
        Column("id", Uuid(as_uuid=True), primary_key=True),
        Column("username", String, nullable=False, unique=True),
        Column("email", String, nullable=False, unique=True),
        Column("mobile_number", String, unique=True),
        Column("password_hash", Text, nullable=False),
        Column("role", String, nullable=False),
        Column("is_active", Boolean, nullable=False),
        Column("created_at", DateTime(timezone=True), nullable=False),
        Column("last_login_ip", String),
        Column("last_login_at", DateTime(timezone=True)),
        Column("failed_login_attempts", Integer, nullable=False),
        Column("locked_until", DateTime(timezone=True)),
        Column("created_by_admin_id", Uuid(as_uuid=True)),
    )
    cases = Table(
        "cases",
        metadata,
        Column("id", Uuid(as_uuid=True), primary_key=True),
        Column("case_reference", String, nullable=False, unique=True),
        Column("title", String, nullable=False),
        Column("description", Text),
        Column("category", String, nullable=False),
        Column("status", String, nullable=False),
        Column("created_by", Uuid(as_uuid=True), nullable=False),
        Column("created_at", DateTime(timezone=True), nullable=False),
        Column("updated_at", DateTime(timezone=True), nullable=False),
    )
    audit_logs = Table("audit_logs", metadata, Column("id", Integer, primary_key=True))
    engine = create_engine("sqlite://")
    metadata.create_all(engine)

    with engine.begin() as target:
        report = perform_migration(target, source_path, "fixture", apply=True)
        assert len(target.execute(select(users)).all()) == 2
        imported_officer = target.execute(
            select(users).where(users.c.id == officer_id)
        ).mappings().one()
        assert imported_officer["created_by_admin_id"] == admin_id
        assert len(target.execute(select(cases)).all()) == 1
        assert len(target.execute(select(audit_logs)).all()) == 0
        archive = Table(ARCHIVE_TABLE_NAME, MetaData(), autoload_with=target)
        assert len(target.execute(select(archive)).all()) == 2

    assert report["users_inserted"] == 2
    assert report["cases_inserted"] == 1
    assert report["audit_archived_new"] == 2
    assert report["otp_rows_excluded"] == 1
    assert report["audit_chain_linked"] == 2
    assert (tmp_path / report["backup_file"]).exists()

    with engine.begin() as target:
        rerun = perform_migration(target, source_path, "fixture", apply=False)
    assert rerun["users_inserted"] == 0
    assert rerun["cases_inserted"] == 0
    assert rerun["audit_archived_new"] == 0
    assert rerun["audit_archived_existing"] == 2
