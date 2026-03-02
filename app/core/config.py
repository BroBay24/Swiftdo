"""Centralized application configuration from environment variables.

This file loads `.env` values and exposes a strongly-typed settings object.
"""

from dataclasses import dataclass
import os

from dotenv import load_dotenv


load_dotenv()


def _to_bool(value: str, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _to_int(value: str | None, default: int) -> int:
    if value is None or value == "":
        return default
    return int(value)


def _split_csv(value: str | None, default: list[str]) -> list[str]:
    if not value:
        return default
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    """Immutable app settings used across modules."""

    app_name: str
    app_env: str
    debug: bool

    redis_url: str
    redis_key_prefix: str

    odoo_url: str
    odoo_db: str
    odoo_username: str
    odoo_api_key: str
    odoo_timeout_seconds: int

    otp_length: int
    otp_expiry_seconds: int
    otp_max_attempts: int
    otp_request_cooldown_seconds: int
    otp_secret_key: str

    session_ttl_seconds: int
    session_protected_paths: list[str]

    @classmethod
    def from_env(cls) -> "Settings":
        """Build settings from environment variables with defaults."""
        required = {
            "REDIS_URL": os.getenv("REDIS_URL"),
            "ODOO_URL": os.getenv("ODOO_URL"),
            "ODOO_DB": os.getenv("ODOO_DB"),
            "ODOO_USERNAME": os.getenv("ODOO_USERNAME"),
            "ODOO_API_KEY": os.getenv("ODOO_API_KEY"),
            "OTP_SECRET_KEY": os.getenv("OTP_SECRET_KEY"),
        }
        missing = [key for key, value in required.items() if not value]
        if missing:
            raise ValueError(f"Missing required environment variables: {', '.join(missing)}")

        return cls(
            app_name=os.getenv("APP_NAME", "Odoo AI Backend"),
            app_env=os.getenv("APP_ENV", "development"),
            debug=_to_bool(os.getenv("DEBUG"), default=False),
            redis_url=required["REDIS_URL"] or "",
            redis_key_prefix=os.getenv("REDIS_KEY_PREFIX", "odoo_ai"),
            odoo_url=required["ODOO_URL"] or "",
            odoo_db=required["ODOO_DB"] or "",
            odoo_username=required["ODOO_USERNAME"] or "",
            odoo_api_key=required["ODOO_API_KEY"] or "",
            odoo_timeout_seconds=_to_int(os.getenv("ODOO_TIMEOUT_SECONDS"), default=15),
            otp_length=_to_int(os.getenv("OTP_LENGTH"), default=6),
            otp_expiry_seconds=_to_int(os.getenv("OTP_EXPIRY_SECONDS"), default=300),
            otp_max_attempts=_to_int(os.getenv("OTP_MAX_ATTEMPTS"), default=5),
            otp_request_cooldown_seconds=_to_int(
                os.getenv("OTP_REQUEST_COOLDOWN_SECONDS"),
                default=60,
            ),
            otp_secret_key=required["OTP_SECRET_KEY"] or "",
            session_ttl_seconds=_to_int(os.getenv("SESSION_TTL_SECONDS"), default=86400),
            session_protected_paths=_split_csv(os.getenv("SESSION_PROTECTED_PATHS"), ["/chat"]),
        )


settings = Settings.from_env()
