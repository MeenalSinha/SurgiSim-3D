"""Configurable in-process rate limiter & brute-force protection (Phase 12)."""
from __future__ import annotations

from collections import OrderedDict
import threading
import time
from typing import Callable, Iterable, Optional


class _Bucket:
    __slots__ = ("count", "window_start")

    def __init__(self, now: float) -> None:
        self.count = 0
        self.window_start = now


class RateLimitMiddleware:
    """
    Bounded process-local ASGI rate limiter with route-specific limits and trusted-proxy support.
    Note: Multi-worker production deployments must back rate limiting with a shared store (e.g. PostgreSQL/Redis).
    """

    def __init__(
        self,
        app,
        window: int = 60,
        login_limit: int = 15,
        simulate_limit: int = 60,
        report_limit: int = 30,
        max_buckets: int = 10000,
        trust_proxy_headers: bool = False,
        trusted_proxies: Optional[Iterable[str]] = None,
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
        self._max_buckets = max(16, int(max_buckets))
        self._trust_proxy_headers = trust_proxy_headers
        self._trusted_proxies: set[str] = set(trusted_proxies or ("127.0.0.1", "::1"))
        self._on_limit_exceeded = on_limit_exceeded
        self._buckets: OrderedDict[str, _Bucket] = OrderedDict()
        self._lock = threading.Lock()

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()

    def bucket_count(self) -> int:
        with self._lock:
            return len(self._buckets)

    def _get_ip(self, scope) -> str:
        client = scope.get("client")
        peer_ip = client[0] if client else "unknown"
        if self._trust_proxy_headers and peer_ip in self._trusted_proxies:
            for name, value in scope.get("headers", []):
                if name.lower() == b"x-forwarded-for":
                    forwarded = value.decode("ascii", errors="ignore").split(",")[0].strip()
                    if forwarded:
                        return forwarded[:64]
        return peer_ip

    def _evict_if_needed(self, now: float) -> None:
        if len(self._buckets) < self._max_buckets:
            return
        # First pass: prune expired windows
        expired = [k for k, b in self._buckets.items() if now - b.window_start >= self._window]
        for k in expired:
            del self._buckets[k]
        # Second pass: LRU eviction if still at capacity
        while len(self._buckets) >= self._max_buckets:
            self._buckets.popitem(last=False)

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
            bucket = self._buckets.get(key)
            if bucket is None:
                self._evict_if_needed(now)
                bucket = _Bucket(now)
                self._buckets[key] = bucket
            else:
                self._buckets.move_to_end(key)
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
