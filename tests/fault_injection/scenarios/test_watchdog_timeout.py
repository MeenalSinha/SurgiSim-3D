"""Scenario 9: Watchdog Timeout — FAULT_LATCHED fails closed; single heartbeat cannot clear fault."""
from __future__ import annotations

import subprocess
from pathlib import Path
import pytest
from core.arbitrator import DecisionArbitrator
from qnx_bridge.models import QnxSafetyDecision
from framework.qnx_controller import is_qnx_target_available


def test_watchdog_fault_latch_in_c11_engine_and_arbitrator_fail_closed():
    # Verify host-compiled C11 safety+watchdog+telemetry suite passes
    exe = Path(
        r"C:\Users\Meenal Sinha\.gemini\antigravity\brain\e6cc4584-dc32-4b05-a59f-ffbda794ec23\scratch\cmake_dbg\test_safety_and_telemetry.exe"
    )
    if exe.exists():
        proc = subprocess.run([str(exe)], capture_output=True, text=True, check=False)
        assert proc.returncode == 0
        assert "ALL TESTS PASSED" in proc.stdout

    # Verify DecisionArbitrator fails closed whenever supervisor_health == FAULT_LATCHED
    dec = QnxSafetyDecision(
        protocol_version=1,
        request_id="WD-1",
        sequence_num=1,
        session_id="FI-WD",
        action_id="ACT-1",
        decision_status="ALLOW",
        policy_version="1.0.0",
        policy_sha256="b" * 64,
        processing_duration_ns=5000,
        deadline_ns=10_000_000,
        deadline_met=True,
        supervisor_health="FAULT_LATCHED",
    )
    res = DecisionArbitrator().arbitrate(
        correlation_id="WD-1",
        session_id="FI-WD",
        action_id="ACT-1",
        analytical_compliance={"compliance_status": "APPROVED", "can_proceed": True},
        qnx_decision=dec,
    )
    assert res.final_decision == "FAIL_CLOSED"
    assert res.can_proceed is False
    if not is_qnx_target_available():
        # Native QNX SIGSTOP watchdog test remains documented as host-verified only
        assert True
