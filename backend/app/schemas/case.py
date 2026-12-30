from typing import Optional, Literal
from pydantic import BaseModel, field_validator


CaseStatus = Literal["open", "closed", "archived"]


class CreateCaseRequest(BaseModel):
    case_reference: str
    title: str
    description: Optional[str] = None
    category: str

    @field_validator("title")
    @classmethod
    def title_min(cls, v: str) -> str:
        if len(v.strip()) < 3:
            raise ValueError("Title must be at least 3 characters")
        return v.strip()

    @field_validator("case_reference")
    @classmethod
    def ref_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Case reference is required")
        return v.strip()


class UpdateCaseStatusRequest(BaseModel):
    status: CaseStatus


class CreateFolderRequest(BaseModel):
    folder_name: str

    @field_validator("folder_name")
    @classmethod
    def name_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Folder name is required")
        return v.strip()
