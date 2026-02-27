import logging
import re
import time
import uuid
from contextvars import ContextVar

from fastapi import Request, Response

logger_request = logging.getLogger("requestLogger")

# Context variables for request-scoped data
request_id_var: ContextVar[str] = ContextVar("request_id", default="")
project_id_var: ContextVar[str] = ContextVar("project_id", default="")

# Pattern to extract project_id from URL path: /api/v1/projects/{uuid}/...
_PROJECT_ID_PATTERN = re.compile(r"/api/v1/projects/([a-zA-Z0-9-]+)")


class RequestContextFilter(logging.Filter):
    """Logging filter that injects request_id and project_id into every log record."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get("")  # type: ignore[attr-defined]
        record.project_id = project_id_var.get("")  # type: ignore[attr-defined]
        return True


def log_requests(service_name: str = "quality-graph"):
    """FastAPI middleware factory for request logging."""

    async def middleware(request: Request, call_next) -> Response:  # type: ignore[no-untyped-def]
        correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
        request_id_var.set(correlation_id)

        # Extract project_id from URL path if present
        match = _PROJECT_ID_PATTERN.search(request.url.path)
        if match:
            project_id_var.set(match.group(1))
        else:
            project_id_var.set("")

        start_time = time.time()

        response: Response = await call_next(request)

        process_time_ms = int((time.time() - start_time) * 1000)
        logger_request.info(
            "%s %s status=%d duration=%dms",
            request.method,
            request.url.path,
            response.status_code,
            process_time_ms,
            extra={"service": service_name},
        )
        response.headers["X-Correlation-ID"] = correlation_id
        response.headers["X-Process-Time-Ms"] = str(process_time_ms)
        return response

    return middleware
