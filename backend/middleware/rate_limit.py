"""Configurable in-process rate limiter & brute-force protection (Phase 12)."""
from __future__ import annotations

from collections import defaultdict
import threading
import time
from typing import Callable, Optional


class _Bucket:
    __slots__ = ("count", "window_start")

    def __init__(self, now: float) -> None:
        self.count = 0
        self.window_start = now


class RateLimitMiddleware:
    """
    Process-local ASGI rate limiter with route-specific limits.
    Note: Multi-worker production deployments must back rate limiting with a shared store (e.g. PostgreSQL/Redis).
    """

    def __init__(
        self,
        app,
        window: int = 60,
        login_limit: int = 15,
        simulate_limit: int = 60,
        report_limit: int = 30,
        trust_proxy_headers: bool = False,
        on_limit_exceeded: Optional[Callable[[str, str], None]] = None,
    ) -> None:
        self.app = app
        self._window = window
        self._limits: dict[str, int] = {
            "/v1/token": login_limit,
            "/v1/simulate": simulate_limit,
            "/simulate": simulate_limit,
            "/v1/report": report_limit,
        }
        self._trust_proxy_headers = trust_proxy_headers
        self._on_limit_exceeded = on_limit_exceeded
        self._buckets: dict[str, _Bucket] = defaultdict(lambda: _Bucket(time.monotonic()))
        self._lock = threading.Lock()

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()

    def _get_ip(self, scope) -> str:
        if self._trust_proxy_headers:
            for name, value in scope.get("headers", []):
                if name == b"x-forwarded-for":
                    return value.decode(errors="ignore").split(",")[0].strip()
        client = scope.get("client")
        return client[0] if client else "unknown"

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        max_calls = self._limits.get(path)
        if max_calls is None:
            await self.app(scope, receive, send)
            return

        ip = self._get_ip(scope)
        key = f"{path}:{ip}"
        now = time.monotonic()

        with self._lock:
            bucket = self._buckets[key]
            if now - bucket.window_start >= self._window:
                bucket.count = 0
                bucket.window_start = now
            bucket.count += 1
            count = bucket.count
            retry_after = max(1, int(self._window - (now - bucket.window_start)))

        if count > max_calls:
            if self._on_limit_exceeded is not None:
                self._on_limit_exceeded(path, ip)
            retry = str(retry_after).encode()
            body = (
                b'{"detail":"Rate limit exceeded. Max '
                + str(max_calls).encode()
                + b" requests per "
                + str(self._window).encode()
                + b's.","retry_after_seconds":'
                + retry
                + b"}"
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
