from collections.abc import AsyncGenerator

from redis.asyncio import Redis, from_url

from app.config.settings import settings

redis_pool: Redis = from_url(
    settings.redis.REDIS_URL,
    decode_responses=True,
)


async def get_redis() -> AsyncGenerator[Redis, None]:
    """FastAPI dependency that yields an async Redis client."""
    yield redis_pool
