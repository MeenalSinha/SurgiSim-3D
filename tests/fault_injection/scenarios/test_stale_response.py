"""Scenario 8: Stale or Out-of-Order Response with Valid HMAC — rejected and fails closed."""
from __future__ import annotations

import asyncio
import pytest
from qnx_bridge.client import QnxBridgeClient
from qnx_bridge.exceptions import QnxReplayError
from qnx_bridge.framing import decode_header, decode_payload_and_verify, encode_frame
from qnx_bridge.models import ActionProposal, Position3D
from qnx_bridge.protocol import HEADER_SIZE, HMAC_SIZE, MsgType
from framework.network_controller import FaultyTcpServer
from tests.integration.conftest import TEST_HMAC_KEY, TEST_POLICY_SHA


@pytest.mark.asyncio
async def test_stale_response_with_valid_hmac_rejected():
    async def _handler(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        hdr = await reader.readexactly(HEADER_SIZE)
        _, _, plen = decode_header(hdr, 65536)
        pb = await reader.readexactly(plen)
        tb = await reader.readexactly(HMAC_SIZE)
        req = decode_payload_and_verify(hdr, pb, tb, TEST_HMAC_KEY)
        # Valid HMAC but stale request_id/sequence_num
        writer.write(
            encode_frame(
                MsgType.SAFETY_DECISION,
                {
                    "protocol_version": 1,
                    "request_id": "STALE-OLD-ID",
                    "sequence_num": req["sequence_num"],
                    "session_id": req["session_id"],
                    "action_id": req["action_id"],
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
        await writer.drain()
        writer.close()

    srv = FaultyTcpServer(_handler)
    port = await srv.start()
    client = QnxBridgeClient(host="127.0.0.1", port=port, hmac_key=TEST_HMAC_KEY)
    try:
        with pytest.raises(QnxReplayError):
            await client.send_action_proposal(
                ActionProposal(
                    request_id="CUR-REQ-1", sequence_num=1, session_id="FI-STALE",
                    action_id="ACT-1", organ="liver", action_type="incision",
                    position=Position3D(x=-5.0, y=-5.0, z=-5.0),
                    patient_baseline_risk=0.1, request_timestamp_utc="2026-12-11T00:00:00Z",
                )
            )
    finally:
        await client.close()
        await srv.stop()
