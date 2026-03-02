"""Request/response schemas for authentication endpoints."""

from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class RequestOTPRequest(BaseModel):
    """Payload for OTP generation."""

    platform: Literal["whatsapp", "telegram"]
    identifier: str = Field(min_length=3, max_length=80, description="Phone number or Telegram ID")
    email: EmailStr


class VerifyOTPRequest(BaseModel):
    """Payload for OTP verification."""

    platform: Literal["whatsapp", "telegram"]
    identifier: str = Field(min_length=3, max_length=80)
    email: EmailStr
    otp: str = Field(min_length=4, max_length=10)


class RequestOTPResponse(BaseModel):
    """Response for request OTP endpoint."""

    message: str
    expires_in: int
    debug_otp: str | None = None


class VerifyOTPResponse(BaseModel):
    """Response containing session token after OTP verification."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int
