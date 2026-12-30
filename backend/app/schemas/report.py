from typing import Optional, Literal
from pydantic import BaseModel


ReportType = Literal["case_summary", "forensic", "chain_of_custody", "examination"]


class GenerateReportRequest(BaseModel):
    report_type: ReportType
    case_id: Optional[str] = None
    evidence_id: Optional[str] = None
    notes: Optional[str] = None
