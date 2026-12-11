"""Scenario 5: Delayed Response and Timeout — boundary & timeout exceedance fail closed."""
from __future__ import annotations

import pytest
from core.arbitrator import DecisionArbitrator
from qnx_bridge.client import QnxBridgeClient
from qnx_bridge.exceptions import QnxTimeoutError
from qnx_bridge.models import ActionProposal, Position3D
from tests.integration.conftest import QnxTestDoubleServer, TEST_HMAC_KEY, TEST_POLICY_SHA


@pytest.mark.asyncio
async def test_delayed_response_exceeding_timeout_fails_closed():
    srv = QnxTestDoubleServer(delay_s=0.35)
    port = await srv.start()
    client = QnxBridgeClient(
        host="127.0.0.1",
        port=port,
        hmac_key=TEST_HMAC_KEY,
        request_timeout_ms=100,
        expected_policy_version="1.0.0",
        expected_policy_sha256=TEST_POLICY_SHA,
    )
    try:
        err = None
        try:
            await client.send_action_proposal(
                ActionProposal(
                    request_id="DELAY-1",
                    sequence_num=1,
                    session_id="FI-DELAY",
                    action_id="ACT-1",
                    organ="liver",
                    action_type="incision",
                    position=Position3D(x=-5.0, y=-5.0, z=-5.0),
                    patient_baseline_risk=0.1,
                    request_timestamp_utc="2026-12-11T00:00:00Z",
                )
            )
        except QnxTimeoutError as exc:
            err = exc
        assert err is not None
        assert client.health.connected is False
        res = DecisionArbitrator().arbitrate(
            correlation_id="DELAY-1",
            session_id="FI-DELAY",
            action_id="ACT-1",
            analytical_compliance={"compliance_status": "APPROVED", "can_proceed": True},
            qnx_error=err,
        )
        assert res.final_decision == "FAIL_CLOSED"
        assert res.can_proceed is False
    finally:
        await client.close()
        await srv.stop()
