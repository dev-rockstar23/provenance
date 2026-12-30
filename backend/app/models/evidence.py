import uuid
from datetime import date, datetime
from typing import Optional
from sqlalchemy import String, BigInteger, ForeignKey, DateTime, Date, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db import Base


class Evidence(Base):
    __tablename__ = "evidence"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4, index=True
    )
    # Public-facing UUID — also used as the on-disk storage filename
    evidence_uid: Mapped[uuid.UUID] = mapped_column(
        unique=True, nullable=False, default=uuid.uuid4, index=True
    )
    case_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("cases.id"), nullable=False, index=True
    )
    folder_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("evidence_folders.id"), nullable=True
    )

    # File metadata
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    # Local path or r2:// object reference; evidence is AES-256-GCM encrypted at rest
    storage_path: Mapped[str] = mapped_column(Text, nullable=False)

    # IMMUTABLE BASELINE — set once at registration, NEVER overwritten
    sha256_hash: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )

    # Evidence metadata
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    collection_date: Mapped[date] = mapped_column(Date, nullable=False)
    collection_location: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Custody
    registered_by: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )
    current_custodian: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )

    # Status fields
    # integrity_status: verified | compromised | unchecked
    integrity_status: Mapped[str] = mapped_column(
        String(20), default="unchecked", nullable=False, index=True
    )
    # lifecycle_status: active | in_transfer | retired
    lifecycle_status: Mapped[str] = mapped_column(
        String(20), default="active", nullable=False, index=True
    )

    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )

    # Relationships
    case = relationship("Case", back_populates="evidence", lazy="select")
    folder = relationship("EvidenceFolder", back_populates="evidence", lazy="select")
    registered_by_user = relationship(
        "User",
        foreign_keys=[registered_by],
        back_populates="registered_evidence",
        lazy="select",
    )
    current_custodian_user = relationship(
        "User",
        foreign_keys=[current_custodian],
        lazy="select",
    )
    custody_events = relationship(
        "CustodyEvent", back_populates="evidence", lazy="select"
    )
    integrity_checks = relationship(
        "IntegrityCheck", back_populates="evidence", lazy="select"
    )

    def __repr__(self) -> str:
        return f"<Evidence {self.evidence_uid}: {self.original_filename}>"
