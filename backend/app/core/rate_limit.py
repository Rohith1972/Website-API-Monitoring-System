import logging
import time
from collections import defaultdict, deque
from threading import Lock

import redis
from fastapi import HTTPException, Request, status

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_memory_buckets: dict[str, deque[float]] = defaultdict(deque)
_memory_lock = Lock()


def _check_redis_limit(key: str, max_requests: int, window_seconds: int) -> bool | None:
    settings = get_settings()
    try:
        client = redis.Redis.from_url(
            settings.redis_url,
            socket_connect_timeout=0.5,
            socket_timeout=0.5,
        )
        now = time.time()
        window_start = now - window_seconds
        pipe = client.pipeline()
        pipe.zremrangebyscore(key, 0, window_start)
        pipe.zcard(key)
        pipe.zadd(key, {f"{now}": now})
        pipe.expire(key, window_seconds)
        results = pipe.execute()
        current_count = int(results[1])
        return current_count < max_requests
    except Exception:
        return None


def _check_memory_limit(key: str, max_requests: int, window_seconds: int) -> bool:
    now = time.time()
    window_start = now - window_seconds
    with _memory_lock:
        bucket = _memory_buckets[key]
        while bucket and bucket[0] <= window_start:
            bucket.popleft()
        if len(bucket) >= max_requests:
            return False
        bucket.append(now)
        return True


def reset_memory_rate_limits() -> None:
    with _memory_lock:
        _memory_buckets.clear()


def rate_limit(scope: str, max_requests: int, window_seconds: int):
    """FastAPI dependency enforcing sliding-window rate limits (Redis with memory fallback)."""

    def _dependency(request: Request) -> None:
        settings = get_settings()
        if settings.app_env == "testing":
            return
        client_ip = request.client.host if request.client else "unknown"
        key = f"ratelimit:{scope}:{client_ip}"
        allowed = _check_redis_limit(key, max_requests, window_seconds)
        if allowed is None:
            allowed = _check_memory_limit(key, max_requests, window_seconds)
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please slow down and try again later.",
            )

    return _dependency
