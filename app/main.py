"""FastAPI application setup, router registration, and lifecycle wiring."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.controllers.auth_controller import router as auth_router
from app.api.controllers.chat_controller import router as chat_router
from app.clients.odoo_client import OdooJsonRpcClient
from app.clients.redis_client import RedisClient
from app.core.config import settings
from app.middleware.session_middleware import SessionMiddleware
from app.services.otp_service import OTPService


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize shared clients/services on startup and close them on shutdown."""
    redis_client = RedisClient(
        url=settings.redis_url,
        key_prefix=settings.redis_key_prefix,
    )
    await redis_client.connect()

    odoo_client = OdooJsonRpcClient(settings)
    otp_service = OTPService(redis_client=redis_client, settings=settings)

    app.state.redis_client = redis_client
    app.state.odoo_client = odoo_client
    app.state.otp_service = otp_service

    try:
        yield
    finally:
        await odoo_client.close()
        await redis_client.close()


app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
    lifespan=lifespan,
)

app.add_middleware(SessionMiddleware, settings=settings)

app.include_router(auth_router)
app.include_router(chat_router)


@app.get("/health", tags=["system"])
async def healthcheck() -> dict[str, str]:
    """Health endpoint for readiness/liveness probe."""
    return {"status": "ok"}
