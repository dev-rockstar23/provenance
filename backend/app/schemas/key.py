from typing import Optional
from pydantic import BaseModel


class CreateKeyRequest(BaseModel):
    label: str
    scope: str


class AssignKeyRequest(BaseModel):
    officer_id: Optional[str] = None
    analyst_id: Optional[str] = None
