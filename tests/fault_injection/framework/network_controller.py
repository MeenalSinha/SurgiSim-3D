"""Loopback-only TCP fault-injection server (delays, drops, corruption, stale frames)."""
from __future__ import annotations

import asyncio
from typing import Callable, Optional

from framework.fault_controller import assert_isolated_test_environment


class FaultyTcpServer:
    def __init__(self, handler: Callable[[asyncio.StreamReader, asyncio.StreamWriter], asyncio.Future | object]) -> None:
        assert_isolated_test_environment(host="127.0.0.1")
        self._handler = handler
        self._server: Optional[asyncio.Server] = None
        self.port: int = 0

    async def start(self) -> int:
        self._server = await asyncio.start_server(self._handler, "127.0.0.1", 0)
        self.port = int(self._server.sockets[0].getsockname()[1])
        return self.port

    async def stop(self) -> None:
        if self._server is not None:
            self._server.close()
            await self._server.wait_closed()
            self._server = None
