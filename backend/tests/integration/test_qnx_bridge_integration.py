"""Phase 15 Integration (Tier: Host + QNX_TEST_DOUBLE): SRT1 TCP Bridge & Protocol Validation."""
from __future__ import annotations

import pytest
from qnx_bridge.client import QnxBridgeClient
from qnx_bridge.exceptions import QnxPolicyMismatchError, QnxReplayError
from qnx_bridge.models import ActionProposal, Position3D
from qnx_bridge.protocol import MsgType
from tests.integration.conftest import QnxTestDoubleServer, TEST_HMAC_KEY, TEST_POLICY_SHA


@pytest.mark.asyncio
async def test_qnx_bridge_allow_flag_and_policy_mismatch():
    def _custom_handler(mtype: MsgType, req: dict):
        if mtype == MsgType.HEALTH_REQ:
            return MsgType.HEALTH_RESP, {
                "protocol_version": 1,
                "request_id": req["request_id"],
                "supervisor_health": "HEALTHY",
                "policy_version": "1.0.0",
                "policy_sha256": TEST_POLICY_SHA,
                "uptime_s": 5,
                "deadline_misses": 0,
            }
        return MsgType.SAFETY_DECISION, {
            "protocol_version": 1,
            "request_id": req["request_id"],
            "sequence_num": req["sequence_num"],
            "session_id": req["session_id"],
            "action_id": req["action_id"],
            "decision_status": "FLAG",
            "applicable_rule_ids": ["QNX-CAUTION-1"],
            "reason_codes": ["MODERATE_PROXIMITY"],
            "policy_version": "1.0.0",
            "policy_sha256": TEST_POLICY_SHA,
            "processing_duration_ns": 12000,
            "deadline_ns": 10_000_000,
            "deadline_met": True,
            "supervisor_health": "HEALTHY",
        }

    srv = QnxTestDoubleServer(handler=_custom_handler)
    port = await srv.start()
    client = QnxBridgeClient(
        host="127.0.0.1",
        port=port,
        hmac_key=TEST_HMAC_KEY,
        expected_policy_version="1.0.0",
        expected_policy_sha256=TEST_POLICY_SHA,
    )
    try:
        health = await client.check_health("HLT-1")
        assert health.supervisor_health == "HEALTHY"
        dec = await client.send_action_proposal(
            ActionProposal(
                request_id="REQ-INT-1",
                sequence_num=1,
                session_id="S-INT",
                action_id="ACT-0001",
                organ="liver",
                action_type="incision",
                position=Position3D(x=-2.0, y=-2.0, z=-2.0),
                patient_baseline_risk=0.1,
                request_timestamp_utc="2026-12-11T00:00:00Z",
            )
        )
        assert dec.decision_status == "FLAG"

        with pytest.raises(QnxReplayError):
            await client.send_action_proposal(
                ActionProposal(
                    request_id="REQ-INT-2",
                    sequence_num=1,
                    session_id="S-INT",
                    action_id="ACT-0002",
                    organ="liver",
                    action_type="incision",
                    position=Position3D(x=-2.0, y=-2.0, z=-2.0),
                    patient_baseline_risk=0.1,
                    request_timestamp_utc="2026-12-11T00:00:00Z",
                )
            )

        bad_policy_client = QnxBridgeClient(
            host="127.0.0.1",
            port=port,
            hmac_key=TEST_HMAC_KEY,
            expected_policy_version="2.0.0",
            expected_policy_sha256=TEST_POLICY_SHA,
        )
        with pytest.raises(QnxPolicyMismatchError):
            await bad_policy_client.send_action_proposal(
                ActionProposal(
                    request_id="REQ-INT-3",
                    sequence_num=1,
                    session_id="S-INT-2",
                    action_id="ACT-0001",
                    organ="liver",
                    action_type="incision",
                    position=Position3D(x=-2.0, y=-2.0, z=-2.0),
                    patient_baseline_risk=0.1,
                    request_timestamp_utc="2026-12-11T00:00:00Z",
                )
            )
        await bad_policy_client.close()
    finally:
        await client.close()
        await srv.stop()
