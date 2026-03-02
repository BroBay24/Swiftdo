"""Async Odoo JSON-RPC client.

This client authenticates against Odoo and allows calling model methods.
Only email existence check is used for authentication flow.
"""

import asyncio
from typing import Any

import httpx

from app.core.config import Settings


class OdooJsonRpcClient:
    """JSON-RPC client for Odoo using shared async HTTP connection."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._uid: int | None = None
        self._auth_lock = asyncio.Lock()
        self._http = httpx.AsyncClient(
            base_url=self._settings.odoo_url.rstrip("/"),
            timeout=self._settings.odoo_timeout_seconds,
            headers={"Content-Type": "application/json"},
        )

    async def close(self) -> None:
        """Close HTTP resources."""
        await self._http.aclose()

    async def _jsonrpc(self, service: str, method: str, args: list[Any]) -> Any:
        payload = {
            "jsonrpc": "2.0",
            "method": "call",
            "params": {
                "service": service,
                "method": method,
                "args": args,
            },
            "id": 1,
        }
        response = await self._http.post("/jsonrpc", json=payload)
        response.raise_for_status()
        data = response.json()
        if data.get("error"):
            message = data["error"].get("message", "Unknown Odoo RPC error")
            raise RuntimeError(f"Odoo RPC error: {message}")
        return data.get("result")

    async def _ensure_authenticated(self) -> int:
        """Authenticate once and cache uid for subsequent calls."""
        if self._uid is not None:
            return self._uid

        async with self._auth_lock:
            if self._uid is not None:
                return self._uid

            uid = await self._jsonrpc(
                service="common",
                method="authenticate",
                args=[
                    self._settings.odoo_db,
                    self._settings.odoo_username,
                    self._settings.odoo_api_key,
                    {},
                ],
            )
            if not uid:
                raise RuntimeError("Failed to authenticate to Odoo")
            self._uid = int(uid)
            return self._uid

    async def execute_kw(
        self,
        model: str,
        method: str,
        args: list[Any] | None = None,
        kwargs: dict[str, Any] | None = None,
    ) -> Any:
        """Call Odoo object service execute_kw."""
        uid = await self._ensure_authenticated()
        return await self._jsonrpc(
            service="object",
            method="execute_kw",
            args=[
                self._settings.odoo_db,
                uid,
                self._settings.odoo_api_key,
                model,
                method,
                args or [],
                kwargs or {},
            ],
        )

    async def email_exists(self, email: str) -> bool:
        """Validate email existence in Odoo users/partners.

        This supports passwordless OTP flow by checking only email presence.
        """
        normalized = email.strip().lower()

        user_count = await self.execute_kw(
            model="res.users",
            method="search_count",
            args=[[["login", "=", normalized]]],
        )
        if int(user_count) > 0:
            return True

        partner_count = await self.execute_kw(
            model="res.partner",
            method="search_count",
            args=[[["email", "=", normalized]]],
        )
        return int(partner_count) > 0
