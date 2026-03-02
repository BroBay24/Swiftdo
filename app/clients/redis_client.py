"""Async Redis client wrapper.

Provides small helper methods for OTP/session persistence operations.
"""

from collections.abc import Mapping

from redis.asyncio import Redis


class RedisClient:
    """Thin abstraction over redis-py asyncio client."""

    def __init__(self, url: str, key_prefix: str) -> None:
        self._url = url
        self._prefix = key_prefix
        self._redis: Redis | None = None

    async def connect(self) -> None:
        """Create Redis connection pool and verify connectivity."""
        self._redis = Redis.from_url(self._url, decode_responses=True)
        await self._redis.ping()

    async def close(self) -> None:
        """Close Redis connection cleanly."""
        if self._redis is not None:
            await self._redis.aclose()

    def key(self, raw_key: str) -> str:
        """Namespace all keys with configured prefix."""
        return f"{self._prefix}:{raw_key}"

    @property
    def client(self) -> Redis:
        if self._redis is None:
            raise RuntimeError("Redis client is not connected")
        return self._redis

    async def set_value(self, key: str, value: str, ttl_seconds: int | None = None) -> None:
        await self.client.set(self.key(key), value, ex=ttl_seconds)

    async def get_value(self, key: str) -> str | None:
        return await self.client.get(self.key(key))

    async def exists(self, key: str) -> bool:
        return bool(await self.client.exists(self.key(key)))

    async def delete(self, key: str) -> None:
        await self.client.delete(self.key(key))

    async def set_hash(self, key: str, values: Mapping[str, str], ttl_seconds: int | None = None) -> None:
        namespaced = self.key(key)
        await self.client.hset(namespaced, mapping=values)
        if ttl_seconds:
            await self.client.expire(namespaced, ttl_seconds)

    async def get_hash(self, key: str) -> dict[str, str]:
        return await self.client.hgetall(self.key(key))

    async def increment_hash_field(self, key: str, field: str, step: int = 1) -> int:
        return await self.client.hincrby(self.key(key), field, step)

    async def ttl(self, key: str) -> int:
        return await self.client.ttl(self.key(key))
