"""Redis utility classes for caching, distributed locks, and deduplication."""

import uuid
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from redis.asyncio import Redis


class RedisClient:
    """Thin wrapper around async Redis with common cache operations."""

    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def get(self, key: str) -> str | None:
        return await self._redis.get(key)

    async def set(self, key: str, value: str) -> None:
        await self._redis.set(key, value)

    async def set_with_ttl(self, key: str, value: str, ttl: int) -> None:
        """Set a key with expiration in seconds."""
        await self._redis.set(key, value, ex=ttl)

    async def delete(self, key: str) -> None:
        await self._redis.delete(key)

    async def exists(self, key: str) -> bool:
        return bool(await self._redis.exists(key))


class DistributedLock:
    """Redis-based distributed lock using SET NX EX pattern."""

    def __init__(self, redis: Redis, key: str, ttl: int = 300) -> None:
        self._redis = redis
        self._key = f"collector:lock:{key}"
        self._ttl = ttl
        self._token = str(uuid.uuid4())

    async def acquire(self) -> bool:
        return bool(
            await self._redis.set(self._key, self._token, nx=True, ex=self._ttl)
        )

    _RELEASE_SCRIPT = """
    if redis.call("get", KEYS[1]) == ARGV[1] then
        return redis.call("del", KEYS[1])
    else
        return 0
    end
    """

    async def release(self) -> None:
        """Atomically release the lock only if we still own it."""
        await self._redis.eval(self._RELEASE_SCRIPT, 1, self._key, self._token)

    @asynccontextmanager
    async def __call__(self) -> AsyncGenerator[bool, None]:
        acquired = await self.acquire()
        try:
            yield acquired
        finally:
            if acquired:
                await self.release()


class PushDedup:
    """Push deduplication: one auto-push per project+stage+type."""

    PREFIX = "push:dedup"
    DEFAULT_TTL = 30 * 24 * 3600  # 30 days

    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    def _key(self, project_id: str, stage: str, push_type: str) -> str:
        return f"{self.PREFIX}:{project_id}:{stage}:{push_type}"

    async def is_pushed(self, project_id: str, stage: str, push_type: str) -> bool:
        return bool(await self._redis.exists(self._key(project_id, stage, push_type)))

    async def mark_pushed(
        self, project_id: str, stage: str, push_type: str, ttl: int | None = None
    ) -> None:
        await self._redis.set(
            self._key(project_id, stage, push_type), "1", ex=ttl or self.DEFAULT_TTL
        )


class WebhookIdempotency:
    """Webhook event deduplication based on event_id."""

    PREFIX = "webhook:idempotent"
    DEFAULT_TTL = 24 * 3600  # 24 hours

    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    def _key(self, event_id: str) -> str:
        return f"{self.PREFIX}:{event_id}"

    async def is_duplicate(self, event_id: str) -> bool:
        return bool(await self._redis.exists(self._key(event_id)))

    async def mark_processed(self, event_id: str, ttl: int | None = None) -> None:
        await self._redis.set(self._key(event_id), "1", ex=ttl or self.DEFAULT_TTL)
