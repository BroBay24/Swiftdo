"""OTP and session management service.

Handles OTP generation, secure verification, rate-limiting, and session creation.
"""

import hmac
import hashlib
import secrets

from app.clients.redis_client import RedisClient
from app.core.config import Settings


class OTPError(Exception):
    """Raised for OTP-related validation or policy failures."""


class OTPService:
    """Business logic for OTP request/verify flow."""

    def __init__(self, redis_client: RedisClient, settings: Settings) -> None:
        self._redis = redis_client
        self._settings = settings

    def _otp_key(self, platform: str, identifier: str) -> str:
        return f"otp:{platform}:{identifier}"

    def _cooldown_key(self, platform: str, identifier: str) -> str:
        return f"otp_cooldown:{platform}:{identifier}"

    def _session_key(self, platform: str, identifier: str) -> str:
        return f"session:{platform}:{identifier}"

    def _hash_otp(self, otp_code: str) -> str:
        return hmac.new(
            key=self._settings.otp_secret_key.encode("utf-8"),
            msg=otp_code.encode("utf-8"),
            digestmod=hashlib.sha256,
        ).hexdigest()

    def _generate_otp(self) -> str:
        min_value = 10 ** (self._settings.otp_length - 1)
        max_value = (10 ** self._settings.otp_length) - 1
        return str(secrets.randbelow(max_value - min_value + 1) + min_value)

    async def request_otp(self, platform: str, identifier: str, email: str) -> dict[str, str | int]:
        """Create OTP with cooldown and TTL policy.

        NOTE: Replace the returned debug OTP with real email delivery provider in production.
        """
        cooldown_key = self._cooldown_key(platform, identifier)
        if await self._redis.exists(cooldown_key):
            ttl_left = await self._redis.ttl(cooldown_key)
            raise OTPError(f"OTP already requested. Retry in {max(ttl_left, 1)} seconds")

        otp_code = self._generate_otp()
        otp_hash = self._hash_otp(otp_code)

        await self._redis.set_hash(
            key=self._otp_key(platform, identifier),
            values={
                "email": email.strip().lower(),
                "otp_hash": otp_hash,
                "attempts": "0",
            },
            ttl_seconds=self._settings.otp_expiry_seconds,
        )
        await self._redis.set_value(
            key=cooldown_key,
            value="1",
            ttl_seconds=self._settings.otp_request_cooldown_seconds,
        )

        response: dict[str, str | int] = {
            "message": "OTP created",
            "expires_in": self._settings.otp_expiry_seconds,
        }
        if self._settings.debug:
            response["debug_otp"] = otp_code

        return response

    async def verify_otp(
        self,
        platform: str,
        identifier: str,
        email: str,
        otp_code: str,
    ) -> dict[str, str | int]:
        """Verify OTP with attempt limit and create session token."""
        otp_key = self._otp_key(platform, identifier)
        payload = await self._redis.get_hash(otp_key)
        if not payload:
            raise OTPError("OTP not found or expired")

        stored_email = payload.get("email", "")
        if stored_email != email.strip().lower():
            raise OTPError("Email does not match OTP request")

        attempts = int(payload.get("attempts", "0"))
        if attempts >= self._settings.otp_max_attempts:
            await self._redis.delete(otp_key)
            raise OTPError("Maximum OTP attempts exceeded")

        incoming_hash = self._hash_otp(otp_code)
        stored_hash = payload.get("otp_hash", "")

        if not hmac.compare_digest(incoming_hash, stored_hash):
            current_attempts = await self._redis.increment_hash_field(otp_key, "attempts", 1)
            attempts_left = max(self._settings.otp_max_attempts - current_attempts, 0)
            raise OTPError(f"Invalid OTP. Attempts left: {attempts_left}")

        session_token = secrets.token_urlsafe(48)
        session_key = self._session_key(platform, identifier)

        await self._redis.set_hash(
            key=session_key,
            values={
                "token": session_token,
                "email": stored_email,
                "platform": platform,
                "identifier": identifier,
            },
            ttl_seconds=self._settings.session_ttl_seconds,
        )
        await self._redis.delete(otp_key)

        return {
            "access_token": session_token,
            "token_type": "bearer",
            "expires_in": self._settings.session_ttl_seconds,
        }

    async def validate_session(self, platform: str, identifier: str, token: str) -> dict[str, str] | None:
        """Validate session token bound to platform+identifier."""
        payload = await self._redis.get_hash(self._session_key(platform, identifier))
        if not payload:
            return None

        stored_token = payload.get("token", "")
        if not hmac.compare_digest(stored_token, token):
            return None

        return payload
