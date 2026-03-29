"""
Simple in-process token-bucket rate limiter.
Limits /simulate to MAX_CALLS_PER_WINDOW requests per IP per window.

For multi-worker production, replace the in-memory store with Redis:
    import redis; r = redis.Redis(); r.incr(f"rl:{ip}"); r.expire(...)

Starlette/FastAPI import is deferred so this module is importable
even before fastapi is installed (useful for test isolation).
"""
import time
import threading
from collections import defaultdict

MAX_CALLS_PER_WINDOW: int = 60
WINDOW_SECONDS: int = 60
RATE_LIMITED_PATHS: set = {"/simulate", "/v1/simulate"}


class _Bucket:
    __slots__ = ("count", "window_start")

    def __init__(self, now: float):
        self.count = 0
        self.window_start = now


class RateLimitMiddleware:
    """ASGI middleware — works with Starlette/FastAPI."""

    def __init__(self, app, max_calls: int = MAX_CALLS_PER_WINDOW,
                 window: int = WINDOW_SECONDS):
        self.app = app
        self._max_calls = max_calls
        self._window = window
        self._buckets: dict[str, _Bucket] = defaultdict(lambda: _Bucket(time.monotonic()))
        self._lock = threading.Lock()

    def _get_ip(self, scope) -> str:
        for name, value in scope.get("headers", []):
            if name == b"x-forwarded-for":
                return value.decode().split(",")[0].strip()
        client = scope.get("client")
        return client[0] if client else "unknown"

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope.get("path") not in RATE_LIMITED_PATHS:
            await self.app(scope, receive, send)
            return

        ip = self._get_ip(scope)
        now = time.monotonic()

        with self._lock:
            bucket = self._buckets[ip]
            if now - bucket.window_start >= self._window:
                bucket.count = 0
                bucket.window_start = now
            bucket.count += 1
            count = bucket.count

        if count > self._max_calls:
            retry_after = int(self._window - (now - self._buckets[ip].window_start))
            retry = str(max(retry_after, 1)).encode()
            body = (
                b'{"detail":"Rate limit exceeded. '
                b'Max ' + str(self._max_calls).encode() +
                b' requests per ' + str(self._window).encode() +
                b's.","retry_after_seconds":' + retry + b'}'
            )
            await send({
                "type": "http.response.start",
                "status": 429,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"retry-after", retry),
                ],
            })
            await send({"type": "http.response.body", "body": body})
            return

        await self.app(scope, receive, send)
