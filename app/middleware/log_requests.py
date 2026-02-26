import time
import uuid
from logging import getLogger

from fastapi import Request, Response

logger = getLogger(__name__)
logger_request = getLogger("requestLogger")


def log_requests(service_name: str = "quality-graph"):
    """FastAPI middleware factory for request logging."""

    async def middleware(request: Request, call_next) -> Response:  # type: ignore[no-untyped-def]
        correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
        start_time = time.time()

        response: Response = await call_next(request)

        process_time_ms = int((time.time() - start_time) * 1000)
        logger_request.info(
            f"[{service_name}] {request.method} {request.url.path} "
            f"status={response.status_code} duration={process_time_ms}ms "
            f"correlation_id={correlation_id}"
        )
        response.headers["X-Correlation-ID"] = correlation_id
        response.headers["X-Process-Time-Ms"] = str(process_time_ms)
        return response

    return middleware
