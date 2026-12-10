"""Fail-closed DecisionArbitrator reconciling analytical and QNX safety decisions."""
from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

from qnx_bridge.exceptions import QnxBridgeError
from qnx_bridge.models import QnxSafetyDecision

FinalDecisionType = Literal["APPROVED", "ADVISORY", "FLAGGED", "BLOCKED", "FAIL_CLOSED"]


class FinalArbitrationResult(BaseModel):
    """Canonical arbitration outcome. Defaults to FAIL_CLOSED / can_proceed=False."""

    correlation_id: str
    session_id: str
    action_id: str
    analytical_outcome: str
    qnx_outcome: str = "UNAVAILABLE"
    final_decision: FinalDecisionType = "FAIL_CLOSED"
    can_proceed: bool = False
    fail_closed_triggered: bool = True
    arbitration_reason: str = "Default fail-closed state"
    qnx_telemetry: dict[str, Any] = Field(default_factory=dict)


class DecisionArbitrator:
    """
    Reconciles Python analytical ComplianceGuardrailAgent output with
    independent QNX Safety Supervisor decisions per DECISION_ARBITRATION.md.
    """

    def arbitrate(
        self,
        *,
        correlation_id: str,
        session_id: str,
        action_id: str,
        analytical_compliance: dict[str, Any],
        qnx_decision: Optional[QnxSafetyDecision] = None,
        qnx_error: Optional[Exception] = None,
    ) -> FinalArbitrationResult:
        raw_status = analytical_compliance.get("compliance_status")
        if not isinstance(raw_status, str) or not raw_status.strip():
            return FinalArbitrationResult(
                correlation_id=correlation_id,
                session_id=session_id,
                action_id=action_id,
                analytical_outcome="INVALID",
                qnx_outcome="UNAVAILABLE",
                final_decision="FAIL_CLOSED",
                can_proceed=False,
                fail_closed_triggered=True,
                arbitration_reason="Fail-closed: missing or invalid analytical compliance_status",
            )
        analytical_outcome = raw_status.strip().upper()
        raw_can_proceed = analytical_compliance.get("can_proceed")
        if not isinstance(raw_can_proceed, bool):
            return FinalArbitrationResult(
                correlation_id=correlation_id,
                session_id=session_id,
                action_id=action_id,
                analytical_outcome=analytical_outcome,
                qnx_outcome="UNAVAILABLE",
                final_decision="FAIL_CLOSED",
                can_proceed=False,
                fail_closed_triggered=True,
                arbitration_reason="Fail-closed: non-boolean analytical can_proceed rejected",
            )
        analytical_can_proceed = raw_can_proceed

        # 1. QNX error or absent QNX decision ALWAYS fails closed
        if qnx_error is not None or qnx_decision is None:
            reason_code = (
                qnx_error.reason_code
                if isinstance(qnx_error, QnxBridgeError)
                else "QNX_UNAVAILABLE"
            )
            detail = str(qnx_error) if qnx_error is not None else "No QNX decision received"
            return FinalArbitrationResult(
                correlation_id=correlation_id,
                session_id=session_id,
                action_id=action_id,
                analytical_outcome=analytical_outcome,
                qnx_outcome="UNAVAILABLE",
                final_decision="FAIL_CLOSED",
                can_proceed=False,
                fail_closed_triggered=True,
                arbitration_reason=f"Fail-closed ({reason_code}): {detail}",
                qnx_telemetry={"error_reason_code": reason_code},
            )

        qnx_telemetry = {
            "processing_duration_ns": qnx_decision.processing_duration_ns,
            "deadline_ns": qnx_decision.deadline_ns,
            "deadline_met": qnx_decision.deadline_met,
            "supervisor_health": qnx_decision.supervisor_health,
            "policy_version": qnx_decision.policy_version,
            "policy_sha256": qnx_decision.policy_sha256,
            "applicable_rule_ids": list(qnx_decision.applicable_rule_ids),
            "reason_codes": list(qnx_decision.reason_codes),
        }

        # 2. Supervisor unhealthy or deadline missed -> FAIL_CLOSED
        if qnx_decision.supervisor_health != "HEALTHY":
            return FinalArbitrationResult(
                correlation_id=correlation_id,
                session_id=session_id,
                action_id=action_id,
                analytical_outcome=analytical_outcome,
                qnx_outcome=qnx_decision.decision_status,
                final_decision="FAIL_CLOSED",
                can_proceed=False,
                fail_closed_triggered=True,
                arbitration_reason=(
                    f"Fail-closed: QNX supervisor_health is {qnx_decision.supervisor_health}"
                ),
                qnx_telemetry=qnx_telemetry,
            )

        if not qnx_decision.deadline_met:
            return FinalArbitrationResult(
                correlation_id=correlation_id,
                session_id=session_id,
                action_id=action_id,
                analytical_outcome=analytical_outcome,
                qnx_outcome=qnx_decision.decision_status,
                final_decision="FAIL_CLOSED",
                can_proceed=False,
                fail_closed_triggered=True,
                arbitration_reason="Fail-closed: QNX evaluation exceeded configured deadline",
                qnx_telemetry=qnx_telemetry,
            )

        # 3. QNX BLOCK is absolute
        if qnx_decision.decision_status == "BLOCK":
            rules = ", ".join(qnx_decision.applicable_rule_ids) or "QNX_POLICY"
            return FinalArbitrationResult(
                correlation_id=correlation_id,
                session_id=session_id,
                action_id=action_id,
                analytical_outcome=analytical_outcome,
                qnx_outcome="BLOCK",
                final_decision="BLOCKED",
                can_proceed=False,
                fail_closed_triggered=False,
                arbitration_reason=(
                    f"QNX Safety Supervisor issued BLOCK ({rules}); analytical outcome {analytical_outcome} cannot override."
                ),
                qnx_telemetry=qnx_telemetry,
            )

        # 4. Independent analytical BLOCKED cannot be overridden by QNX ALLOW/FLAG
        if analytical_outcome == "BLOCKED" or not analytical_can_proceed:
            return FinalArbitrationResult(
                correlation_id=correlation_id,
                session_id=session_id,
                action_id=action_id,
                analytical_outcome=analytical_outcome,
                qnx_outcome=qnx_decision.decision_status,
                final_decision="BLOCKED",
                can_proceed=False,
                fail_closed_triggered=False,
                arbitration_reason=(
                    f"Analytical guardrail issued BLOCKED; QNX {qnx_decision.decision_status} cannot override analytical block."
                ),
                qnx_telemetry=qnx_telemetry,
            )

        # 5. QNX FLAG or analytical FLAGGED -> FLAGGED
        if qnx_decision.decision_status == "FLAG" or analytical_outcome == "FLAGGED":
            return FinalArbitrationResult(
                correlation_id=correlation_id,
                session_id=session_id,
                action_id=action_id,
                analytical_outcome=analytical_outcome,
                qnx_outcome=qnx_decision.decision_status,
                final_decision="FLAGGED",
                can_proceed=True,
                fail_closed_triggered=False,
                arbitration_reason=(
                    f"Action flagged for caution (analytical={analytical_outcome}, qnx={qnx_decision.decision_status})."
                ),
                qnx_telemetry=qnx_telemetry,
            )

        # 6. QNX ALLOW + analytical ADVISORY -> ADVISORY
        if analytical_outcome == "ADVISORY":
            return FinalArbitrationResult(
                correlation_id=correlation_id,
                session_id=session_id,
                action_id=action_id,
                analytical_outcome=analytical_outcome,
                qnx_outcome="ALLOW",
                final_decision="ADVISORY",
                can_proceed=True,
                fail_closed_triggered=False,
                arbitration_reason="QNX ALLOW reconciled with analytical ADVISORY.",
                qnx_telemetry=qnx_telemetry,
            )

        # 7. QNX ALLOW + analytical APPROVED + all checks healthy -> APPROVED
        if analytical_outcome == "APPROVED" and qnx_decision.decision_status == "ALLOW":
            return FinalArbitrationResult(
                correlation_id=correlation_id,
                session_id=session_id,
                action_id=action_id,
                analytical_outcome="APPROVED",
                qnx_outcome="ALLOW",
                final_decision="APPROVED",
                can_proceed=True,
                fail_closed_triggered=False,
                arbitration_reason="All analytical and deterministic QNX safety checks passed.",
                qnx_telemetry=qnx_telemetry,
            )

        # Fallback: unknown state fails closed
        return FinalArbitrationResult(
            correlation_id=correlation_id,
            session_id=session_id,
            action_id=action_id,
            analytical_outcome=analytical_outcome,
            qnx_outcome=qnx_decision.decision_status,
            final_decision="FAIL_CLOSED",
            can_proceed=False,
            fail_closed_triggered=True,
            arbitration_reason=f"Unrecognized analytical outcome: {analytical_outcome}",
            qnx_telemetry=qnx_telemetry,
        )
