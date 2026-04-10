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

    def __init__(self, rules_path: str = "data/compliance_rules.json"):
        self.rules_path = rules_path
        self._rules = []
        self._load_rules()

    def _load_rules(self):
        """Load compliance rules from a JSON file."""
        import json
        import os
        try:
            if os.path.exists(self.rules_path):
                with open(self.rules_path, "r") as f:
                    self._rules = json.load(f)
                log.info(f"ComplianceGuardrailAgent: Loaded {len(self._rules)} rules.")
            else:
                log.error(f"ComplianceGuardrailAgent: Rules file not found at {self.rules_path}")
                self._rules = []
        except Exception as e:
            log.error(f"ComplianceGuardrailAgent: Error loading rules: {e}")
            self._rules = []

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

        for rule in self._rules:
            rule_id = rule["rule_id"]
            name = rule["name"]
            method = rule["method_name"]
            status = rule["status"]
            
            try:
                condition_fn = getattr(self, method)
                if condition_fn(risk_score, structures):
                    triggered.append({
                        "rule_id":   rule_id,
                        "rule_name": name,
                        "status":    status,
                        "severity":  rule["severity"],
                        "message":   rule["message"],
                        "guideline": rule["guideline"],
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
            "total_rules_checked": len(self._rules),
            "agent":              "ComplianceGuardrailAgent",
        }
