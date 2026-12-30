import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, ForeignKey, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db import Base


class KeyRecord(Base):
    """
    Tracks cryptographic key lifecycle metadata.
    Actual key material is NEVER stored here — it lives in env vars or a KMS.
    """
    __tablename__ = "key_records"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4, index=True
    )
    key_uid: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False, index=True
    )
    label: Mapped[str] = mapped_column(String(255), nullable=False)
    scope: Mapped[str] = mapped_column(String(100), nullable=False)  # e.g. evidence-encryption
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    # active | assigned | revoked | retired
    status: Mapped[str] = mapped_column(
        String(20), default="active", nullable=False, index=True
    )

    # Assignment (nullable — key may not yet be assigned)
    assigned_officer: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    assigned_analyst: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    rotated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    revoked_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    retired_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    assigned_officer_user = relationship(
        "User", foreign_keys=[assigned_officer], lazy="select"
    )
    assigned_analyst_user = relationship(
        "User", foreign_keys=[assigned_analyst], lazy="select"
    )
    created_by_user = relationship(
        "User", foreign_keys=[created_by], lazy="select"
    )
