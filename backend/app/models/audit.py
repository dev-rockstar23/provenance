import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, BigInteger, Integer, ForeignKey, DateTime, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db import Base
from app.config import settings


# Use JSONB on PostgreSQL, JSON on SQLite
_JSON = JSONB if settings.is_postgresql else JSON

# BigInteger autoincrement works on PostgreSQL (BIGSERIAL) but not SQLite;
# SQLite requires plain Integer for autoincrement to trigger.
_BigAutoInt = BigInteger if settings.is_postgresql else Integer


class AuditLog(Base):
    """
    Append-only, HMAC-chained, Ed25519-signed audit log.
    The application DB user has INSERT-ONLY permission on this table.
    """
    __tablename__ = "audit_logs"

    # Integer on SQLite, BigInteger on PostgreSQL — both autoincrement for chain ordering
    id: Mapped[int] = mapped_column(_BigAutoInt, primary_key=True, autoincrement=True)
    event_id: Mapped[uuid.UUID] = mapped_column(
        unique=True, nullable=False, default=uuid.uuid4, index=True
    )
    actor_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("users.id"), nullable=True, index=True
    )
    event_type: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True
    )
    target_resource: Mapped[str] = mapped_column(String(100), nullable=False)
    target_id: Mapped[Optional[uuid.UUID]] = mapped_column(nullable=True)
    metadata_json: Mapped[Optional[dict]] = mapped_column(_JSON, nullable=True)
    source_ip: Mapped[str] = mapped_column(String(45), nullable=False)
    result: Mapped[str] = mapped_column(String(10), nullable=False)  # success|failure
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )

    # HMAC chain links
    previous_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    current_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    # Base64-encoded Ed25519 signature of current_hash
    ed25519_signature: Mapped[str] = mapped_column(Text, nullable=False)

    # Relationship (optional — may be null for SYSTEM_INIT)
    actor = relationship("User", foreign_keys=[actor_id], lazy="select")


class OTPVerification(Base):
    __tablename__ = "otp_verifications"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )
    # Argon2id hash of the OTP — NEVER store plaintext OTP
    otp_hash: Mapped[str] = mapped_column(Text, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    used_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    attempt_count: Mapped[int] = mapped_column(default=0, nullable=False)
    # Scope: 'admin_login' — prevents cross-workflow OTP reuse
    purpose: Mapped[str] = mapped_column(String(50), nullable=False)

    # Relationship
    user = relationship("User", back_populates="otp_verifications", lazy="select")
