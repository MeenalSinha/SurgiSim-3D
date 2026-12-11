"""Scenario 6: Invalid or Corrupted Message — bad magic, bad version, bad UTF-8, tampered HMAC."""
from __future__ import annotations

import asyncio
import struct
import pytest
from qnx_bridge.client import QnxBridgeClient
from qnx_bridge.exceptions import QnxFramingError, QnxIntegrityError
from qnx_bridge.framing import encode_frame
from qnx_bridge.models import ActionProposal, Position3D
from qnx_bridge.protocol import MsgType
from framework.network_controller import FaultyTcpServer
from tests.integration.conftest import TEST_HMAC_KEY, TEST_POLICY_SHA


@pytest.mark.asyncio
async def test_corrupted_magic_and_tampered_hmac_rejected():
    mode = "bad_magic"

    async def _handler(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        await reader.readexactly(12)
        if mode == "bad_magic":
            writer.write(struct.pack("!4sHHI", b"XXXX", 1, 2, 10) + b"{}" * 5 + b"\x00" * 32)
        elif mode == "bad_hmac":
            valid = bytearray(
                encode_frame(
                    MsgType.SAFETY_DECISION,
                    {
                        "protocol_version": 1,
                        "request_id": "CORR-2",
                        "sequence_num": 1,
                        "session_id": "FI-CORR",
                        "action_id": "ACT-1",
                        "decision_status": "ALLOW",
                        "applicable_rule_ids": [],
                        "reason_codes": [],
                        "policy_version": "1.0.0",
                        "policy_sha256": TEST_POLICY_SHA,
                        "processing_duration_ns": 1000,
                        "deadline_ns": 10_000_000,
                        "deadline_met": True,
                        "supervisor_health": "HEALTHY",
                    },
                    TEST_HMAC_KEY,
                    65536,
                )
            )
            valid[-1] ^= 0xFF
            writer.write(bytes(valid))
        await writer.drain()
        writer.close()

    srv = FaultyTcpServer(_handler)
    port = await srv.start()
    client = QnxBridgeClient(host="127.0.0.1", port=port, hmac_key=TEST_HMAC_KEY)
    try:
        with pytest.raises(QnxFramingError):
            await client.send_action_proposal(
                ActionProposal(
                    request_id="CORR-1", sequence_num=1, session_id="FI-CORR",
                    action_id="ACT-1", organ="liver", action_type="incision",
                    position=Position3D(x=-5.0, y=-5.0, z=-5.0),
                    patient_baseline_risk=0.1, request_timestamp_utc="2026-12-11T00:00:00Z",
                )
            )
        mode = "bad_hmac"
        with pytest.raises(QnxIntegrityError):
            await client.send_action_proposal(
                ActionProposal(
                    request_id="CORR-2", sequence_num=2, session_id="FI-CORR",
                    action_id="ACT-2", organ="liver", action_type="incision",
                    position=Position3D(x=-5.0, y=-5.0, z=-5.0),
                    patient_baseline_risk=0.1, request_timestamp_utc="2026-12-11T00:00:00Z",
                )
            )
    finally:
        await client.close()
        await srv.stop()
