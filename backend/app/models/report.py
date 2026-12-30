import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, ForeignKey, DateTime, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db import Base
from app.config import settings

_JSON = JSONB if settings.is_postgresql else JSON


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4, index=True
    )
    report_uid: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False, index=True
    )
    case_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("cases.id"), nullable=True
    )
    evidence_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("evidence.id"), nullable=True
    )
    generated_by: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )
    # case_summary | forensic | chain_of_custody | examination
    report_type: Mapped[str] = mapped_column(String(50), nullable=False)
    storage_path: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[Optional[dict]] = mapped_column(_JSON, nullable=True)

    # Relationships
    generated_by_user = relationship("User", foreign_keys=[generated_by], lazy="select")
    case = relationship("Case", foreign_keys=[case_id], lazy="select")
    evidence_item = relationship("Evidence", foreign_keys=[evidence_id], lazy="select")
