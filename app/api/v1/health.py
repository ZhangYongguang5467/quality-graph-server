from logging import getLogger

from fastapi import APIRouter, Depends
from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.schemas import HealthCheckResponse
from app.database.database_setup import get_session
from app.database.redis_setup import get_redis

logger = getLogger(__name__)

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthCheckResponse)
async def health_check(
    session: AsyncSession = Depends(get_session),
    redis: Redis = Depends(get_redis),
) -> HealthCheckResponse:
    """Health check endpoint that verifies DB and Redis connectivity."""
    db_status = "connected"
    redis_status = "connected"

    try:
        await session.execute(text("SELECT 1"))
    except Exception:
        logger.warning("Health check: database unreachable")
        db_status = "disconnected"

    try:
        await redis.ping()
    except Exception:
        logger.warning("Health check: redis unreachable")
        redis_status = "disconnected"

    overall = "healthy" if db_status == "connected" and redis_status == "connected" else "degraded"

    return HealthCheckResponse(
        status=overall,
        service="quality-graph",
        version="0.1.0",
        database=db_status,
        redis=redis_status,
    )
