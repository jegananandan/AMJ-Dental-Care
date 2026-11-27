from typing import Optional
from pydantic import BaseModel, EmailStr, field_validator, model_validator
import re


class SendOTPRequest(BaseModel):
    email: Optional[EmailStr] = None
    mobile_number: Optional[str] = None
    country_code: str = "+91"

    @field_validator("mobile_number")
    @classmethod
    def validate_mobile(cls, v):
        if v is None or v == "":
            return None
        v = re.sub(r"[\s\-]", "", v)
        if not re.match(r"^\d{7,15}$", v):
            raise ValueError("Invalid mobile number format")
        return v

    @field_validator("country_code")
    @classmethod
    def validate_country_code(cls, v):
        v = v.strip()
        if not re.match(r"^\+\d{1,4}$", v):
            raise ValueError("Invalid country code format (e.g. +91)")
        return v

    @model_validator(mode="after")
    def require_email_or_mobile(self):
        if not self.email and not self.mobile_number:
            raise ValueError("Please provide an email address or mobile number")
        return self


class SendOTPResponse(BaseModel):
    message: str
    user_id: str
    expires_in_seconds: int


class VerifyOTPRequest(BaseModel):
    user_id: str
    otp: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    is_new_user: bool = False


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: Optional[str] = None


class AdminLoginRequest(BaseModel):
    email: EmailStr
    password: str


class AdminProfileOut(BaseModel):
    id: str
    user_id: str
    full_name: str
    email: Optional[str] = None
    is_super_admin: bool
    mobile_number: Optional[str] = None

    model_config = {"from_attributes": True}


class AdminLoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    admin: AdminProfileOut
