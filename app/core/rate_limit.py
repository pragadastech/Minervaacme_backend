"""In-memory rate limiting (no Redis required)."""

import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import Request

from app.core.exceptions import AppException

_lock = Lock()
_buckets: dict[str, deque[float]] = defaultdict(deque)


def _prune(bucket: deque[float], cutoff: float) -> None:
    while bucket and bucket[0] <= cutoff:
        bucket.popleft()


async def rate_limit(request: Request, *, limit: int = 60, window: int = 60) -> None:
    """Allow `limit` requests per `window` seconds per client IP + path."""
    client_ip = request.client.host if request.client else "unknown"
    key = f"{client_ip}:{request.url.path}"
    now = time.monotonic()
    cutoff = now - window

    with _lock:
        bucket = _buckets[key]
        _prune(bucket, cutoff)
        if len(bucket) >= limit:
            raise AppException(
                "Rate limit exceeded. Please try again later.",
                status_code=429,
                code="rate_limited",
            )
        bucket.append(now)

        # Bound memory growth for idle keys
        if len(_buckets) > 5000:
            stale = [k for k, v in _buckets.items() if not v or v[-1] < cutoff]
            for k in stale[:1000]:
                _buckets.pop(k, None)
