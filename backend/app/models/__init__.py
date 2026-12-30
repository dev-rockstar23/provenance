"""
Import all models so Alembic autogenerate discovers every table.
Order matters: User first (FK target), then dependents.
"""
from app.models.user import User
from app.models.case import Case, EvidenceFolder
from app.models.evidence import Evidence
from app.models.custody import CustodyEvent
from app.models.audit import AuditLog, OTPVerification
from app.models.integrity import IntegrityCheck
from app.models.key import KeyRecord
from app.models.report import Report

__all__ = [
    "User", "Case", "EvidenceFolder", "Evidence",
    "CustodyEvent", "AuditLog", "OTPVerification",
    "IntegrityCheck", "KeyRecord", "Report",
]
