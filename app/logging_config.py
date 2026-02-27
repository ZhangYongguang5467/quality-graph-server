import logging
import sys

from pythonjsonlogger.json import JsonFormatter


def setup_logging(log_level: str = "INFO") -> None:
    """Configure structured JSON logging for the application."""
    formatter = JsonFormatter(
        fmt="%(timestamp)s %(level)s %(name)s %(message)s %(request_id)s %(project_id)s",
        rename_fields={
            "asctime": "timestamp",
            "levelname": "level",
        },
        datefmt="%Y-%m-%dT%H:%M:%S%z",
    )

    # Import filter here to avoid circular imports
    from app.middleware.log_requests import RequestContextFilter

    context_filter = RequestContextFilter()

    # Console handler (stdout)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.addFilter(context_filter)

    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level.upper())
    root_logger.handlers.clear()
    root_logger.addHandler(console_handler)

    # Request logger — also writes to stdout for unified log collection in Docker
    request_logger = logging.getLogger("requestLogger")
    request_logger.setLevel(logging.DEBUG)
    request_logger.handlers.clear()
    request_logger.addHandler(console_handler)
    request_logger.propagate = False

    # Suppress noisy loggers
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
