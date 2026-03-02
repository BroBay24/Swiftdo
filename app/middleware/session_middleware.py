"""Session middleware for protected endpoints.

Checks platform identifier headers and bearer token against Redis session.
"""

from collections.abc import Iterable

from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.config import Settings


class SessionMiddleware(BaseHTTPMiddleware):
    """Protect configured paths by validating session token from Redis."""

    def __init__(self, app, settings: Settings):
        super().__init__(app)
        self._protected_paths = tuple(settings.session_protected_paths)

    def _is_protected(self, path: str, protected_paths: Iterable[str]) -> bool:
        return any(path == item or path.startswith(f"{item}/") for item in protected_paths)

    async def dispatch(self, request: Request, call_next) -> Response:
        if not self._is_protected(request.url.path, self._protected_paths):
            return await call_next(request)

        platform = request.headers.get("X-Platform", "").strip().lower()
        identifier = request.headers.get("X-Identifier", "").strip()
        auth_header = request.headers.get("Authorization", "").strip()

        if platform not in {"whatsapp", "telegram"}:
            return JSONResponse(status_code=401, content={"detail": "Invalid or missing X-Platform"})

        if not identifier:
            return JSONResponse(status_code=401, content={"detail": "Missing X-Identifier"})

        if not auth_header.lower().startswith("bearer "):
            return JSONResponse(status_code=401, content={"detail": "Missing bearer token"})

        token = auth_header.split(" ", 1)[1].strip()
        otp_service = request.app.state.otp_service
        session_payload = await otp_service.validate_session(platform, identifier, token)
        if not session_payload:
            return JSONResponse(status_code=401, content={"detail": "Invalid or expired session"})

        request.state.session = session_payload
        return await call_next(request)
