"""
Request ID middleware — pure ASGI, no starlette import required.
Attaches a unique X-Request-ID to every request and response.
Stores the ID in a ContextVar accessible anywhere in the call stack.
"""
import uuid
from contextvars import ContextVar

request_id_var: ContextVar[str] = ContextVar("request_id", default="—")


def get_request_id() -> str:
    return request_id_var.get()


class RequestIDMiddleware:
    """Pure ASGI middleware — compatible with any ASGI framework."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # Extract or generate request ID
        req_id = "—"
        for name, value in scope.get("headers", []):
            if name.lower() == b"x-request-id":
                req_id = value.decode()
                break
        if req_id == "—":
            req_id = str(uuid.uuid4())[:8].upper()

        token = request_id_var.set(req_id)
        req_id_bytes = req_id.encode()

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
