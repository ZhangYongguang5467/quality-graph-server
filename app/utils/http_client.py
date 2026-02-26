import asyncio
from logging import getLogger
from typing import Any

import httpx

logger = getLogger(__name__)

# Circuit breaker state
_failure_counts: dict[str, int] = {}
_circuit_open_until: dict[str, float] = {}

FAILURE_THRESHOLD = 3
RECOVERY_TIMEOUT = 60.0
DEFAULT_TIMEOUT = 30.0
MAX_RETRIES = 3


async def request(
    method: str,
    url: str,
    *,
    timeout: float = DEFAULT_TIMEOUT,
    retries: int = MAX_RETRIES,
    **kwargs: Any,
) -> httpx.Response:
    """Make an async HTTP request with circuit breaker and retry.

    Args:
        method: HTTP method (GET, POST, etc.).
        url: Target URL.
        timeout: Request timeout in seconds.
        retries: Max retry attempts.
        **kwargs: Passed to httpx.AsyncClient.request.

    Returns:
        httpx.Response on success.

    Raises:
        httpx.HTTPError: On failure after retries.
    """
    host = httpx.URL(url).host

    # Circuit breaker check
    now = asyncio.get_event_loop().time()
    if _circuit_open_until.get(host, 0) > now:
        raise httpx.ConnectError(f"Circuit breaker open for {host}")

    last_exc: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.request(method, url, **kwargs)
                response.raise_for_status()
                _failure_counts[host] = 0
                return response
        except httpx.HTTPStatusError as exc:
            if 400 <= exc.response.status_code < 500:
                raise
            last_exc = exc
        except httpx.HTTPError as exc:
            last_exc = exc

        _failure_counts[host] = _failure_counts.get(host, 0) + 1
        if _failure_counts[host] >= FAILURE_THRESHOLD:
            _circuit_open_until[host] = asyncio.get_event_loop().time() + RECOVERY_TIMEOUT
            logger.warning(f"Circuit breaker opened for {host}")

        if attempt < retries:
            wait = 2 ** (attempt - 1)
            logger.debug(f"Retry {attempt}/{retries} for {url} in {wait}s")
            await asyncio.sleep(wait)

    raise last_exc or httpx.HTTPError(f"Request failed after {retries} retries")
