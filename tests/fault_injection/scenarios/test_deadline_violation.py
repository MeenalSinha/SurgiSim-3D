"""Scenario 10: Deadline Violation — deadline_met=False fails closed even on QNX ALLOW."""
from __future__ import annotations

from core.arbitrator import DecisionArbitrator
from qnx_bridge.models import QnxSafetyDecision


def test_deadline_violation_fails_closed():
    dec = QnxSafetyDecision(
        protocol_version=1,
        request_id="DL-1",
        sequence_num=1,
        session_id="FI-DL",
        action_id="ACT-1",
        decision_status="ALLOW",
        policy_version="1.0.0",
        policy_sha256="b" * 64,
        processing_duration_ns=15_000_000,
        deadline_ns=10_000_000,
        deadline_met=False,
        supervisor_health="HEALTHY",
    )
    res = DecisionArbitrator().arbitrate(
        correlation_id="DL-1",
        session_id="FI-DL",
        action_id="ACT-1",
        analytical_compliance={"compliance_status": "APPROVED", "can_proceed": True},
        qnx_decision=dec,
    )
    assert res.final_decision == "FAIL_CLOSED"
    assert res.can_proceed is False
    assert "deadline" in res.arbitration_reason.lower()
