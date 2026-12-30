from typing import Optional, Literal
from datetime import date
from pydantic import BaseModel, field_validator


class RegisterEvidenceRequest(BaseModel):
    case_id: str
    folder_id: Optional[str] = None
    description: Optional[str] = None
    category: str
    collection_date: date
    collection_location: Optional[str] = None

    @field_validator("collection_date")
    @classmethod
    def date_not_future(cls, v: date) -> date:
        from datetime import date as _date
        if v > _date.today():
            raise ValueError("Collection date cannot be in the future")
        return v

    @field_validator("description")
    @classmethod
    def description_len(cls, v: Optional[str]) -> Optional[str]:
        if v and len(v) > 2000:
            raise ValueError("Description must not exceed 2000 characters")
        return v


class SaveExaminationRequest(BaseModel):
    notes: str

    @field_validator("notes")
    @classmethod
    def notes_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Notes cannot be empty")
        return v.strip()


ALLOWED_MIME_TYPES = {
    "application/pdf",
    "image/jpeg", "image/png", "image/gif", "image/webp", "image/tiff",
    "video/mp4", "video/mpeg", "video/quicktime", "video/x-msvideo",
    "audio/mpeg", "audio/mp4", "audio/wav", "audio/ogg",
    "application/zip", "application/x-zip-compressed",
    "application/x-tar", "application/gzip",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.ms-excel",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "text/plain", "text/csv", "application/json",
    "application/octet-stream",  # generic binary (logs, raw dumps, PCAP)
    "application/vnd.tcpdump.pcap",
}

ALLOWED_EXTENSIONS = {
    "pdf", "jpg", "jpeg", "png", "gif", "webp", "tiff",
    "mp4", "mpeg", "mpg", "mov", "avi",
    "mp3", "m4a", "wav", "ogg",
    "zip", "tar", "gz", "7z",
    "doc", "docx", "xls", "xlsx",
    "txt", "csv", "json", "log",
    "pcap", "pcapng", "cap",
    "bin", "img", "iso", "dd",
}

MAX_FILE_SIZE_BYTES = 500 * 1024 * 1024  # 500 MB
