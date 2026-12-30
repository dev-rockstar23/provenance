from typing import Optional, Literal
from pydantic import BaseModel, EmailStr, field_validator
import re


UserRole = Literal["admin", "officer", "analyst"]


class CreateUserRequest(BaseModel):
    username: str
    email: EmailStr
    mobile_number: Optional[str] = None
    role: UserRole
    password: str

    @field_validator("username")
    @classmethod
    def username_min(cls, v: str) -> str:
        if len(v.strip()) < 3:
            raise ValueError("Username must be at least 3 characters")
        return v.strip()

    @field_validator("password")
    @classmethod
    def password_min(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v

    @field_validator("mobile_number")
    @classmethod
    def validate_mobile(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        digits = re.sub(r"\D", "", v)
        if len(digits) not in (10, 12):
            raise ValueError("Mobile number must be 10 digits")
        return digits


class UpdateUserRequest(BaseModel):
    email: Optional[EmailStr] = None
    mobile_number: Optional[str] = None


class ResetPasswordRequest(BaseModel):
    new_password: str

    @field_validator("new_password")
    @classmethod
    def password_min(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v
