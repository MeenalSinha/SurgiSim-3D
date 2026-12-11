"""Scenario 1: QNX Supervisor Crash — fail-closed + controlled recovery verification."""
from __future__ import annotations

import pytest
from core.arbitrator import DecisionArbitrator
from qnx_bridge.models import ActionProposal, Position3D, QnxSafetyDecision
from qnx_bridge.protocol import MsgType
from tests.integration.conftest import QnxTestDoubleServer, TEST_HMAC_KEY, TEST_POLICY_SHA
from qnx_bridge.client import QnxBridgeClient


@pytest.mark.asyncio
async def test_supervisor_crash_fails_closed_and_requires_health_recovery():
    supervisor_up = True

    def _handler(mtype: MsgType, req: dict):
        if not supervisor_up:
            if mtype == MsgType.HEALTH_REQ:
                return MsgType.HEALTH_RESP, {
                    "protocol_version": 1,
                    "request_id": req["request_id"],
                    "supervisor_health": "UNAVAILABLE",
                    "policy_version": "1.0.0",
                    "policy_sha256": TEST_POLICY_SHA,
                    "uptime_s": 0,
                    "deadline_misses": 0,
                }
            return MsgType.SAFETY_DECISION, {
                "protocol_version": 1,
                "request_id": req["request_id"],
                "sequence_num": req["sequence_num"],
                "session_id": req["session_id"],
                "action_id": req["action_id"],
                "decision_status": "UNAVAILABLE",
                "applicable_rule_ids": [],
                "reason_codes": ["SUPERVISOR_UNAVAILABLE"],
                "policy_version": "1.0.0",
                "policy_sha256": TEST_POLICY_SHA,
                "processing_duration_ns": 0,
                "deadline_ns": 10_000_000,
                "deadline_met": False,
                "supervisor_health": "UNAVAILABLE",
            }
        return QnxTestDoubleServer._default_response(mtype, req)

    srv = QnxTestDoubleServer(handler=_handler)
    port = await srv.start()
    client = QnxBridgeClient(
        host="127.0.0.1",
        port=port,
        hmac_key=TEST_HMAC_KEY,
        expected_policy_version="1.0.0",
        expected_policy_sha256=TEST_POLICY_SHA,
    )
    arb = DecisionArbitrator()
    try:
        supervisor_up = False
        err = None
        dec = None
        try:
            dec = await client.send_action_proposal(
                ActionProposal(
                    request_id="FI-SUP-1",
                    sequence_num=1,
                    session_id="FI-S1",
                    action_id="ACT-1",
                    organ="liver",
                    action_type="incision",
                    position=Position3D(x=-5.0, y=-5.0, z=-5.0),
                    patient_baseline_risk=0.1,
                    request_timestamp_utc="2026-12-11T00:00:00Z",
                )
            )
        except Exception as exc:
            err = exc
        res = arb.arbitrate(
            correlation_id="FI-SUP-1",
            session_id="FI-S1",
            action_id="ACT-1",
            analytical_compliance={"compliance_status": "APPROVED", "can_proceed": True},
            qnx_decision=dec,
            qnx_error=err,
        )
        assert res.final_decision == "FAIL_CLOSED"
        assert res.can_proceed is False

        # Restart supervisor & verify explicit health handshake before resuming
        supervisor_up = True
        health = await client.check_health("FI-SUP-HLT")
        assert health.supervisor_health == "HEALTHY"
    finally:
        await client.close()
        await srv.stop()
