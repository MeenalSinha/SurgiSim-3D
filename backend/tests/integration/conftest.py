"""Shared fixtures & clearly labeled QNX_TEST_DOUBLE for Phase 15 host+DB integration tests."""
from __future__ import annotations

import asyncio
import json
import struct
from typing import Callable, Optional

from qnx_bridge.framing import decode_header, decode_payload_and_verify, encode_frame
from qnx_bridge.protocol import HEADER_SIZE, HMAC_SIZE, MsgType

TEST_HMAC_KEY = b"phase15-integration-hmac-key-32b"
TEST_POLICY_SHA = "b" * 64


class QnxTestDoubleServer:
    """
    QNX_TEST_DOUBLE: Isolated asyncio TCP server speaking the exact SRT1+HMAC protocol
    for host integration testing only. Never presented as native QNX execution.
    """

    def __init__(
        self,
        hmac_key: bytes = TEST_HMAC_KEY,
        handler: Optional[Callable[[MsgType, dict], tuple[MsgType, dict]]] = None,
        delay_s: float = 0.0,
    ) -> None:
        self.hmac_key = hmac_key
        self.handler = handler
        self.delay_s = delay_s
        self._server: Optional[asyncio.Server] = None
        self.port: int = 0
        self.received_requests: list[tuple[MsgType, dict]] = []
        self._writers: set[asyncio.StreamWriter] = set()

    async def start(self) -> int:
        self._server = await asyncio.start_server(self._handle_client, "127.0.0.1", 0)
        sock = self._server.sockets[0]
        self.port = int(sock.getsockname()[1])
        return self.port

    async def stop(self) -> None:
        for w in list(self._writers):
            try:
                w.close()
            except Exception:
                pass
        self._writers.clear()
        if self._server is not None:
            self._server.close()
            try:
                await asyncio.wait_for(self._server.wait_closed(), timeout=0.5)
            except asyncio.TimeoutError:
                pass
            self._server = None

    async def _handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self._writers.add(writer)
        try:
            while True:
                try:
                    hdr = await reader.readexactly(HEADER_SIZE)
                except asyncio.IncompleteReadError:
                    break
                _, mtype, plen = decode_header(hdr, 65536)
                payload_bytes = await reader.readexactly(plen)
                tag_bytes = await reader.readexactly(HMAC_SIZE)
                req = decode_payload_and_verify(hdr, payload_bytes, tag_bytes, self.hmac_key)
                self.received_requests.append((mtype, req))

                if self.delay_s > 0:
                    await asyncio.sleep(self.delay_s)

                if self.handler is not None:
                    resp_type, resp_payload = self.handler(mtype, req)
                else:
                    resp_type, resp_payload = self._default_response(mtype, req)

                writer.write(encode_frame(resp_type, resp_payload, self.hmac_key, 65536))
                await writer.drain()
        except Exception:
            pass
        finally:
            self._writers.discard(writer)
            writer.close()

    @staticmethod
    def _default_response(mtype: MsgType, req: dict) -> tuple[MsgType, dict]:
        if mtype == MsgType.HEALTH_REQ:
            return (
                MsgType.HEALTH_RESP,
                {
                    "protocol_version": 1,
                    "request_id": req["request_id"],
                    "supervisor_health": "HEALTHY",
                    "policy_version": "1.0.0",
                    "policy_sha256": TEST_POLICY_SHA,
                    "uptime_s": 42,
                    "deadline_misses": 0,
                },
            )
        pos = req.get("position", {})
        x = float(pos.get("x", 0.0))
        y = float(pos.get("y", 0.0))
        z = float(pos.get("z", 0.0))
        near_zone = (x - 0.1) ** 2 + (y - 0.2) ** 2 + z**2 <= 0.3**2
        status = "BLOCK" if near_zone else "ALLOW"
        return (
            MsgType.SAFETY_DECISION,
            {
                "protocol_version": 1,
                "request_id": req["request_id"],
                "sequence_num": req["sequence_num"],
                "session_id": req["session_id"],
                "action_id": req["action_id"],
                "decision_status": status,
                "applicable_rule_ids": ["QNX-PORTAL-VEIN"] if near_zone else [],
                "reason_codes": ["PORTAL_VEIN_PROXIMITY"] if near_zone else ["CLEAR_PATH"],
                "policy_version": "1.0.0",
                "policy_sha256": TEST_POLICY_SHA,
                "processing_duration_ns": 18500,
                "deadline_ns": 10_000_000,
                "deadline_met": True,
                "supervisor_health": "HEALTHY",
            },
        )
