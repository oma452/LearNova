"""Simple in-process per-IP rate limiting for auth endpoints.

Deliberately dependency-free. State is per worker process, so with N
workers the effective limit is N x the configured value; put a shared
limiter (reverse proxy / Redis) in front for multi-worker deployments.
The client IP is taken from the socket, not X-Forwarded-For, which is
spoofable unless a trusted proxy strips it.
"""

import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import HTTPException, Request

from src.Helpers.config import get_settings

_hits: dict[str, deque] = defaultdict(deque)
_lock = Lock()


def reset_rate_limits() -> None:
    """Clear all counters (tests)."""
    with _lock:
        _hits.clear()


def check_rate_limit(bucket: str, client_ip: str, limit: int, window_seconds: int = 60) -> bool:
    """Record one hit; return False when the caller is over the limit."""
    now = time.monotonic()
    key = f"{bucket}:{client_ip}"
    with _lock:
        hits = _hits[key]
        while hits and hits[0] <= now - window_seconds:
            hits.popleft()
        if len(hits) >= limit:
            return False
        hits.append(now)
        return True


def rate_limit(bucket: str):
    """FastAPI dependency: RATE_LIMIT_PER_MINUTE requests per IP per bucket."""

    async def dependency(request: Request) -> None:
        limit = get_settings().RATE_LIMIT_PER_MINUTE
        client_ip = request.client.host if request.client else "unknown"
        if not check_rate_limit(bucket, client_ip, limit):
            raise HTTPException(
                status_code=429,
                detail="Too many requests. Please try again in a minute.",
                headers={"Retry-After": "60"},
            )

    return dependency
