"""
Request ID middleware — pure ASGI, no starlette import required.
Validates incoming X-Request-ID against strict safe-character rules to prevent
log injection and truncation, or generates a full 128-bit UUIDv4 hex identifier.
"""
from __future__ import annotations

from contextvars import ContextVar
import re
import uuid

request_id_var: ContextVar[str] = ContextVar("request_id", default="—")

_VALID_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._-]{8,64}$")


def get_request_id() -> str:
    return request_id_var.get()


def sanitize_or_generate_request_id(raw_value: bytes | None) -> str:
    if raw_value is not None:
        try:
            decoded = raw_value.decode("ascii").strip()
            if _VALID_REQUEST_ID_RE.fullmatch(decoded):
                return decoded
        except UnicodeDecodeError:
            pass
    return uuid.uuid4().hex


class RequestIDMiddleware:
    """Pure ASGI middleware — compatible with any ASGI framework."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        raw_header: bytes | None = None
        for name, value in scope.get("headers", []):
            if name.lower() == b"x-request-id":
                raw_header = value
                break
        req_id = sanitize_or_generate_request_id(raw_header)

        token = request_id_var.set(req_id)
        req_id_bytes = req_id.encode("ascii")

        async def send_with_header(message):
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                headers.append((b"x-request-id", req_id_bytes))
                message = {**message, "headers": headers}
            await send(message)

        try:
            await self.app(scope, receive, send_with_header)
        finally:
            request_id_var.reset(token)
