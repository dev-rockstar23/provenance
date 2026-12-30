from pydantic import BaseModel


class TransferRequest(BaseModel):
    evidence_id: str
    to_custodian: str
    transfer_reason: str
    transfer_notes: str | None = None


class RejectTransferRequest(BaseModel):
    reason: str
