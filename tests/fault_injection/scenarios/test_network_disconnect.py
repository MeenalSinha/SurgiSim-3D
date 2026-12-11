"""Scenario 4: Host-QNX Network Disconnect — socket drop mid-exchange + reconnect recovery."""
from __future__ import annotations

import asyncio
import pytest
from core.arbitrator import DecisionArbitrator
from qnx_bridge.client import QnxBridgeClient
from qnx_bridge.exceptions import QnxBridgeError
from qnx_bridge.models import ActionProposal, Position3D
from framework.network_controller import FaultyTcpServer
from tests.integration.conftest import QnxTestDoubleServer, TEST_HMAC_KEY, TEST_POLICY_SHA


@pytest.mark.asyncio
async def test_network_disconnect_mid_frame_fails_closed_and_recovers():
    drop_next = True

    async def _handler(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        nonlocal drop_next
        if drop_next:
            drop_next = False
            await reader.readexactly(12)
            writer.close()
            return
        await QnxTestDoubleServer()._handle_client(reader, writer)

    srv = FaultyTcpServer(_handler)
    port = await srv.start()
    client = QnxBridgeClient(
        host="127.0.0.1",
        port=port,
        hmac_key=TEST_HMAC_KEY,
        expected_policy_version="1.0.0",
        expected_policy_sha256=TEST_POLICY_SHA,
    )
    try:
        err = None
        try:
            await client.send_action_proposal(
                ActionProposal(
                    request_id="NET-DROP-1",
                    sequence_num=1,
                    session_id="FI-NET",
                    action_id="ACT-1",
                    organ="liver",
                    action_type="incision",
                    position=Position3D(x=-5.0, y=-5.0, z=-5.0),
                    patient_baseline_risk=0.1,
                    request_timestamp_utc="2026-12-11T00:00:00Z",
                )
            )
        except QnxBridgeError as exc:
            err = exc
        assert err is not None
        res = DecisionArbitrator().arbitrate(
            correlation_id="NET-DROP-1",
            session_id="FI-NET",
            action_id="ACT-1",
            analytical_compliance={"compliance_status": "APPROVED", "can_proceed": True},
            qnx_error=err,
        )
        assert res.final_decision == "FAIL_CLOSED"

        # Recovery: reconnect & health probe succeeds
        health = await client.check_health("NET-REC-1")
        assert health.supervisor_health == "HEALTHY"
    finally:
        await client.close()
        await srv.stop()
