import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, ForeignKey, DateTime, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db import Base


class CustodyEvent(Base):
    __tablename__ = "custody_events"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4, index=True
    )
    evidence_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evidence.id"), nullable=False, index=True
    )
    from_custodian: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )
    to_custodian: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )
    transfer_reason: Mapped[str] = mapped_column(Text, nullable=False)
    transfer_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    initiated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )
    accepted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # status: pending | accepted | rejected
    status: Mapped[str] = mapped_column(
        String(20), default="pending", nullable=False, index=True
    )
    initiated_by: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )

    # Relationships
    evidence = relationship("Evidence", back_populates="custody_events", lazy="select")
    from_custodian_user = relationship(
        "User", foreign_keys=[from_custodian], lazy="select"
    )
    to_custodian_user = relationship(
        "User", foreign_keys=[to_custodian], lazy="select"
    )
    initiated_by_user = relationship(
        "User", foreign_keys=[initiated_by], lazy="select"
    )
