"""Scenario 15: Incompatible Policy Version or Hash — rejected with FAIL_CLOSED, recovers only on match."""
from __future__ import annotations

import pytest
from qnx_bridge.client import QnxBridgeClient
from qnx_bridge.exceptions import QnxPolicyMismatchError
from qnx_bridge.models import ActionProposal, Position3D
from tests.integration.conftest import QnxTestDoubleServer, TEST_HMAC_KEY, TEST_POLICY_SHA


@pytest.mark.asyncio
async def test_policy_sha256_and_version_mismatch_fails_closed_until_matched():
    srv = QnxTestDoubleServer()
    port = await srv.start()
    bad_hash_client = QnxBridgeClient(
        host="127.0.0.1",
        port=port,
        hmac_key=TEST_HMAC_KEY,
        expected_policy_version="1.0.0",
        expected_policy_sha256="f" * 64,
    )
    good_client = QnxBridgeClient(
        host="127.0.0.1",
        port=port,
        hmac_key=TEST_HMAC_KEY,
        expected_policy_version="1.0.0",
        expected_policy_sha256=TEST_POLICY_SHA,
    )
    try:
        with pytest.raises(QnxPolicyMismatchError):
            await bad_hash_client.send_action_proposal(
                ActionProposal(
                    request_id="POL-BAD-1", sequence_num=1, session_id="FI-POL",
                    action_id="ACT-1", organ="liver", action_type="incision",
                    position=Position3D(x=-5.0, y=-5.0, z=-5.0),
                    patient_baseline_risk=0.1, request_timestamp_utc="2026-12-11T00:00:00Z",
                )
            )
        dec = await good_client.send_action_proposal(
            ActionProposal(
                request_id="POL-GOOD-1", sequence_num=1, session_id="FI-POL-OK",
                action_id="ACT-1", organ="liver", action_type="incision",
                position=Position3D(x=-5.0, y=-5.0, z=-5.0),
                patient_baseline_risk=0.1, request_timestamp_utc="2026-12-11T00:00:00Z",
            )
        )
        assert dec.decision_status == "ALLOW"
    finally:
        await bad_hash_client.close()
        await good_client.close()
        await srv.stop()
