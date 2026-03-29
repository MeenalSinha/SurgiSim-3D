"""
Agent 5: Compliance Guardrail Agent
Enforces medical safety rules and blocks or flags dangerous actions.

Rules are defined as named methods to allow pickling (multiprocessing-safe)
and to enable unit testing of individual rules.
"""
from core.logging import get_logger

log = get_logger("agents.compliance")


class ComplianceGuardrailAgent:
    """
    Evaluates surgical actions against an ordered set of safety rules.
    Rules are checked in priority order; BLOCKED rules short-circuit remaining checks.
    """

    # ── Rule definitions ──────────────────────────────────────────────────────
    # Each entry: (rule_id, name, method_name, status, severity, message, guideline)
    RULE_REGISTRY = [
        (
            "CR-001", "Critical Structure Penetration", "_r001",
            "BLOCKED", "CRITICAL",
            "Action penetrates a critical anatomical structure. This action is blocked.",
            "WHO Surgical Safety Checklist — Mandatory stop criterion",
        ),
        (
            "CR-002", "Catastrophic Risk Threshold", "_r002",
            "BLOCKED", "CRITICAL",
            "Risk score exceeds catastrophic threshold (0.85). Action blocked by safety guardrail.",
            "AORN Perioperative Standards — Maximum allowable risk",
        ),
        (
            "CR-003", "High Risk Arterial Proximity", "_r003",
            "FLAGGED", "HIGH",
            "Incision within 40% of arterial diameter. Proceed only with extreme caution.",
            "ASA Practice Guidelines — Vascular proximity alert",
        ),
        (
            "CR-004", "High Overall Risk", "_r004",
            "FLAGGED", "HIGH",
            "Risk score indicates high probability of surgical complication. Surgeon review required.",
            "Joint Commission Safety Standards — High risk notification",
        ),
        (
            "CR-005", "Nerve Region Proximity", "_r005",
            "FLAGGED", "MODERATE",
            "Action in proximity to neural structures. Neurophysiological monitoring recommended.",
            "AANS Neurosurgical Guidelines — Neural monitoring protocol",
        ),
        (
            "CR-006", "Moderate Risk Notification", "_r006",
            "ADVISORY", "MODERATE",
            "Moderate risk detected. Proceed with standard precautions and team confirmation.",
            "Standard surgical protocol — Team awareness",
        ),
        (
            "CR-007", "Safe Action Confirmation", "_r007",
            "APPROVED", "LOW",
            "Action is within safe parameters. Proceed.",
            "Standard surgical protocol — Normal operation",
        ),
    ]

    # ── Rule condition methods (pickling-safe named methods) ──────────────────

    def _r001(self, risk: float, structures: list) -> bool:
        return any(
            s.get("inside_zone") and s.get("criticality") == "critical"
            for s in structures
        )

    def _r002(self, risk: float, structures: list) -> bool:
        return risk >= 0.85

    def _r003(self, risk: float, structures: list) -> bool:
        return any(
            s.get("type") == "artery" and s.get("proximity_ratio", 99) < 0.4
            for s in structures
        )

    def _r004(self, risk: float, structures: list) -> bool:
        return 0.55 <= risk < 0.85

    def _r005(self, risk: float, structures: list) -> bool:
        return any(
            s.get("type") in {"nerve", "nerve_region"} and s.get("proximity_ratio", 99) < 0.6
            for s in structures
        )

    def _r006(self, risk: float, structures: list) -> bool:
        return 0.20 <= risk < 0.55

    def _r007(self, risk: float, structures: list) -> bool:
        return risk < 0.20

    # ── Evaluation ────────────────────────────────────────────────────────────

    def evaluate(self, risk_result: dict) -> dict:
        """
        Evaluate a surgical action against all compliance rules.

        Returns:
            compliance_status : BLOCKED | FLAGGED | ADVISORY | APPROVED
            can_proceed       : bool
            triggered_rules   : list[dict]
            primary_rule      : dict | None
            total_rules_checked : int
        """
        risk_score = risk_result.get("risk_score", 0.0)
        structures = risk_result.get("affected_structures", [])

        triggered: list[dict] = []

        for rule_id, name, method, status, severity, message, guideline in self.RULE_REGISTRY:
            try:
                condition_fn = getattr(self, method)
                if condition_fn(risk_score, structures):
                    triggered.append({
                        "rule_id":   rule_id,
                        "rule_name": name,
                        "status":    status,
                        "severity":  severity,
                        "message":   message,
                        "guideline": guideline,
                    })
                    # BLOCKED rules stop evaluation immediately
                    if status == "BLOCKED":
                        log.warning(
                            "Compliance BLOCKED",
                            extra={
                                "rule_id":    rule_id,
                                "risk_score": risk_score,
                                "structures": len(structures),
                            },
                        )
                        break
            except Exception as exc:
                # Log rule evaluation errors but don't crash the pipeline
                log.error(
                    "Rule evaluation error",
                    extra={"rule_id": rule_id, "error": str(exc)},
                )

        if not triggered:
            triggered.append({
                "rule_id":   "CR-DEFAULT",
                "rule_name": "Default Safe",
                "status":    "APPROVED",
                "severity":  "LOW",
                "message":   "No compliance rules triggered.",
                "guideline": "Standard protocol",
            })

        # Overall status = worst match
        priority = {"BLOCKED": 0, "FLAGGED": 1, "ADVISORY": 2, "APPROVED": 3}
        overall = min(triggered, key=lambda r: priority.get(r["status"], 99))["status"]

        return {
            "compliance_status":  overall,
            "can_proceed":        overall != "BLOCKED",
            "triggered_rules":    triggered,
            "primary_rule":       triggered[0] if triggered else None,
            "total_rules_checked": len(self.RULE_REGISTRY),
            "agent":              "ComplianceGuardrailAgent",
        }
