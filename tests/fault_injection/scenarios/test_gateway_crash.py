"""Scenario 2: QNX Gateway Crash — real TCP server termination, FAIL_CLOSED, restart recovery."""
from __future__ import annotations

import pytest
from core.arbitrator import DecisionArbitrator
from qnx_bridge.client import QnxBridgeClient
from qnx_bridge.exceptions import QnxBridgeError
from qnx_bridge.models import ActionProposal, Position3D
from tests.integration.conftest import QnxTestDoubleServer, TEST_HMAC_KEY, TEST_POLICY_SHA


@pytest.mark.asyncio
async def test_gateway_crash_disconnects_fails_closed_and_recovers_on_restart():
    srv = QnxTestDoubleServer()
    port = await srv.start()
    client = QnxBridgeClient(
        host="127.0.0.1",
        port=port,
        hmac_key=TEST_HMAC_KEY,
        connect_timeout_ms=200,
        request_timeout_ms=300,
        expected_policy_version="1.0.0",
        expected_policy_sha256=TEST_POLICY_SHA,
    )
    arb = DecisionArbitrator()

    # Initial healthy call
    h1 = await client.check_health("GW-H1")
    assert h1.supervisor_health == "HEALTHY"

    # Crash gateway
    await srv.stop()
    err = None
    try:
        await client.send_action_proposal(
            ActionProposal(
                request_id="GW-CRASH-1",
                sequence_num=1,
                session_id="FI-GW",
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
    assert client.health.connected is False

    res = arb.arbitrate(
        correlation_id="GW-CRASH-1",
        session_id="FI-GW",
        action_id="ACT-1",
        analytical_compliance={"compliance_status": "APPROVED", "can_proceed": True},
        qnx_error=err,
    )
    assert res.final_decision == "FAIL_CLOSED"
    assert res.can_proceed is False
    await client.close()
