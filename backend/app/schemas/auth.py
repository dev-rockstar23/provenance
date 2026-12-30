from pydantic import BaseModel, field_validator
import re


class LoginRequest(BaseModel):
    username: str
    password: str

    @field_validator("username")
    @classmethod
    def strip_username(cls, v: str) -> str:
        return v.strip()


class AdminOTPRequest(BaseModel):
    mobile_number: str

    @field_validator("mobile_number")
    @classmethod
    def validate_mobile(cls, v: str) -> str:
        digits = re.sub(r"\D", "", v)
        if len(digits) != 10:
            raise ValueError("Mobile number must be exactly 10 digits")
        return digits


class AdminOTPVerify(BaseModel):
    mobile_number: str
    otp: str

    @field_validator("otp")
    @classmethod
    def validate_otp(cls, v: str) -> str:
        if not v.isdigit() or len(v) != 6:
            raise ValueError("OTP must be exactly 6 digits")
        return v


class TokenResponse(BaseModel):
    message: str


class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    mobile_number: str | None
    role: str
    is_active: bool
    created_at: str
    last_login_ip: str | None
    last_login_at: str | None
    failed_login_attempts: int
    locked_until: str | None

    model_config = {"from_attributes": True}
