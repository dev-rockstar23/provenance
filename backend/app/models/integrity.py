import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, ForeignKey, DateTime, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db import Base


class IntegrityCheck(Base):
    __tablename__ = "integrity_checks"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4, index=True
    )
    evidence_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evidence.id"), nullable=False, index=True
    )
    performed_by: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )
    performed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )
    # Computed hash during this check
    calculated_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    # Snapshot of baseline at time of check (for record-keeping)
    baseline_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    # pass | fail | error
    result: Mapped[str] = mapped_column(String(10), nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    evidence = relationship("Evidence", back_populates="integrity_checks", lazy="select")
    performed_by_user = relationship("User", foreign_keys=[performed_by], lazy="select")
