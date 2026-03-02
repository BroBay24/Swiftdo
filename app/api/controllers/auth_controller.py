"""Authentication controller for OTP request and verification."""

from fastapi import APIRouter, HTTPException, Request, status

from app.schemas.auth import (
    RequestOTPRequest,
    RequestOTPResponse,
    VerifyOTPRequest,
    VerifyOTPResponse,
)
from app.services.otp_service import OTPError


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/request-otp", response_model=RequestOTPResponse)
async def request_otp(payload: RequestOTPRequest, request: Request) -> RequestOTPResponse:
    """Request OTP for an email that exists in Odoo.

    Security note:
    - Only validates email existence in Odoo.
    - Does not require/expose any user password in chat flow.
    """
    odoo_client = request.app.state.odoo_client
    otp_service = request.app.state.otp_service

    email_exists = await odoo_client.email_exists(payload.email)
    if not email_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Email not found in Odoo")

    try:
        result = await otp_service.request_otp(
            platform=payload.platform,
            identifier=payload.identifier,
            email=payload.email,
        )
    except OTPError as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)) from exc

    return RequestOTPResponse(**result)


@router.post("/verify-otp", response_model=VerifyOTPResponse)
async def verify_otp(payload: VerifyOTPRequest, request: Request) -> VerifyOTPResponse:
    """Verify OTP and issue session token bound to platform identifier."""
    otp_service = request.app.state.otp_service

    try:
        result = await otp_service.verify_otp(
            platform=payload.platform,
            identifier=payload.identifier,
            email=payload.email,
            otp_code=payload.otp,
        )
    except OTPError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return VerifyOTPResponse(**result)
