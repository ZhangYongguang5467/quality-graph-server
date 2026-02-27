"""Tests for Redis utility classes."""

import pytest
from unittest.mock import AsyncMock

from app.utils.redis_utils import (
    DistributedLock,
    PushDedup,
    RedisClient,
    WebhookIdempotency,
)


@pytest.fixture
def mock_redis() -> AsyncMock:
    return AsyncMock()


@pytest.mark.asyncio
class TestRedisClient:
    async def test_get(self, mock_redis: AsyncMock) -> None:
        mock_redis.get.return_value = "value"
        client = RedisClient(mock_redis)
        assert await client.get("key") == "value"
        mock_redis.get.assert_awaited_once_with("key")

    async def test_get_missing(self, mock_redis: AsyncMock) -> None:
        mock_redis.get.return_value = None
        client = RedisClient(mock_redis)
        assert await client.get("missing") is None

    async def test_set(self, mock_redis: AsyncMock) -> None:
        client = RedisClient(mock_redis)
        await client.set("key", "value")
        mock_redis.set.assert_awaited_once_with("key", "value")

    async def test_set_with_ttl(self, mock_redis: AsyncMock) -> None:
        client = RedisClient(mock_redis)
        await client.set_with_ttl("key", "value", 60)
        mock_redis.set.assert_awaited_once_with("key", "value", ex=60)

    async def test_delete(self, mock_redis: AsyncMock) -> None:
        client = RedisClient(mock_redis)
        await client.delete("key")
        mock_redis.delete.assert_awaited_once_with("key")

    async def test_exists_true(self, mock_redis: AsyncMock) -> None:
        mock_redis.exists.return_value = 1
        client = RedisClient(mock_redis)
        assert await client.exists("key") is True

    async def test_exists_false(self, mock_redis: AsyncMock) -> None:
        mock_redis.exists.return_value = 0
        client = RedisClient(mock_redis)
        assert await client.exists("key") is False


@pytest.mark.asyncio
class TestDistributedLock:
    async def test_acquire_success(self, mock_redis: AsyncMock) -> None:
        mock_redis.set.return_value = True
        lock = DistributedLock(mock_redis, "sonar:proj-1", ttl=60)
        assert await lock.acquire() is True
        mock_redis.set.assert_awaited_once()

    async def test_acquire_fail(self, mock_redis: AsyncMock) -> None:
        mock_redis.set.return_value = False
        lock = DistributedLock(mock_redis, "sonar:proj-1")
        assert await lock.acquire() is False

    async def test_release_only_if_owner(self, mock_redis: AsyncMock) -> None:
        mock_redis.set.return_value = True
        lock = DistributedLock(mock_redis, "sonar:proj-1")
        await lock.acquire()
        await lock.release()
        mock_redis.eval.assert_awaited_once_with(
            lock._RELEASE_SCRIPT, 1, lock._key, lock._token
        )

    async def test_release_skips_if_not_owner(self, mock_redis: AsyncMock) -> None:
        mock_redis.eval.return_value = 0
        lock = DistributedLock(mock_redis, "sonar:proj-1")
        await lock.release()
        mock_redis.eval.assert_awaited_once()

    async def test_context_manager_acquired(self, mock_redis: AsyncMock) -> None:
        mock_redis.set.return_value = True
        lock = DistributedLock(mock_redis, "sonar:proj-1")
        async with lock() as acquired:
            assert acquired is True

    async def test_context_manager_not_acquired(self, mock_redis: AsyncMock) -> None:
        mock_redis.set.return_value = False
        lock = DistributedLock(mock_redis, "sonar:proj-1")
        async with lock() as acquired:
            assert acquired is False


@pytest.mark.asyncio
class TestPushDedup:
    async def test_not_pushed(self, mock_redis: AsyncMock) -> None:
        mock_redis.exists.return_value = 0
        dedup = PushDedup(mock_redis)
        assert await dedup.is_pushed("p1", "proposal", "knowledge_graph") is False

    async def test_already_pushed(self, mock_redis: AsyncMock) -> None:
        mock_redis.exists.return_value = 1
        dedup = PushDedup(mock_redis)
        assert await dedup.is_pushed("p1", "proposal", "knowledge_graph") is True

    async def test_mark_pushed(self, mock_redis: AsyncMock) -> None:
        dedup = PushDedup(mock_redis)
        await dedup.mark_pushed("p1", "proposal", "knowledge_graph")
        mock_redis.set.assert_awaited_once_with(
            "push:dedup:p1:proposal:knowledge_graph", "1", ex=30 * 24 * 3600
        )

    async def test_mark_pushed_custom_ttl(self, mock_redis: AsyncMock) -> None:
        dedup = PushDedup(mock_redis)
        await dedup.mark_pushed("p1", "design", "result", ttl=3600)
        mock_redis.set.assert_awaited_once_with(
            "push:dedup:p1:design:result", "1", ex=3600
        )


@pytest.mark.asyncio
class TestWebhookIdempotency:
    async def test_not_duplicate(self, mock_redis: AsyncMock) -> None:
        mock_redis.exists.return_value = 0
        idem = WebhookIdempotency(mock_redis)
        assert await idem.is_duplicate("evt-123") is False

    async def test_is_duplicate(self, mock_redis: AsyncMock) -> None:
        mock_redis.exists.return_value = 1
        idem = WebhookIdempotency(mock_redis)
        assert await idem.is_duplicate("evt-123") is True

    async def test_mark_processed(self, mock_redis: AsyncMock) -> None:
        idem = WebhookIdempotency(mock_redis)
        await idem.mark_processed("evt-123")
        mock_redis.set.assert_awaited_once_with(
            "webhook:idempotent:evt-123", "1", ex=24 * 3600
        )
