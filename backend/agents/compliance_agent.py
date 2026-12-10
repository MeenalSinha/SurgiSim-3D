"""
Agent 5: Compliance Guardrail Agent
Enforces deterministic analytical safety rules with strict fail-closed loading & evaluation.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Optional

from core.logging import get_logger

log = get_logger("agents.compliance")

_DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
_ALLOWED_STATUSES = {"BLOCKED", "FLAGGED", "ADVISORY", "APPROVED"}
_REQUIRED_RULE_FIELDS = ("rule_id", "name", "method_name", "status", "severity", "message", "guideline")


class ComplianceGuardrailAgent:
    """
    Evaluates surgical actions against an ordered set of validated safety rules.
    Fails closed on missing, empty, or malformed compliance rules, or rule evaluation errors.
    """

    def __init__(self, rules_path: Optional[str | Path] = None) -> None:
        self.rules_path = Path(rules_path) if rules_path else (_DEFAULT_DATA_DIR / "compliance_rules.json")
        self._rules: list[dict[str, Any]] = []
        self._load_rules()

    def _load_rules(self) -> None:
        """Load and strictly validate compliance rules; never silently fall back to empty rules."""
        if not self.rules_path.exists() or not self.rules_path.is_file():
            raise ValueError(f"Compliance rules file not found: {self.rules_path}")

        try:
            rules = json.loads(self.rules_path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise ValueError(f"Malformed JSON in compliance rules {self.rules_path}: {exc}") from exc

        if not isinstance(rules, list) or len(rules) == 0:
            raise ValueError(f"Compliance rules file must contain a non-empty list: {self.rules_path}")

        seen_ids: set[str] = set()
        for idx, rule in enumerate(rules):
            if not isinstance(rule, dict):
                raise ValueError(f"Compliance rule at index {idx} must be an object")
            for field in _REQUIRED_RULE_FIELDS:
                val = rule.get(field)
                if not isinstance(val, str) or not val.strip():
                    raise ValueError(f"Compliance rule at index {idx} missing/empty field '{field}'")
            rid = rule["rule_id"]
            if rid in seen_ids:
                raise ValueError(f"Duplicate compliance rule_id: {rid}")
            seen_ids.add(rid)

            if rule["status"] not in _ALLOWED_STATUSES:
                raise ValueError(f"Invalid status '{rule['status']}' in rule {rid}")
            method_name = rule["method_name"]
            if not method_name.startswith("_r") or not callable(getattr(self, method_name, None)):
                raise ValueError(f"Unknown rule evaluation method '{method_name}' in rule {rid}")

        self._rules = rules
        log.info(f"ComplianceGuardrailAgent: Loaded and validated {len(self._rules)} rules.")

    # ── Rule condition methods ──────────────────────────────────────────────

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

    # ── Evaluation ──────────────────────────────────────────────────────────

    @staticmethod
    def _fail_closed_result(reason: str, rules_checked: int = 0) -> dict[str, Any]:
        rule = {
            "rule_id": "CR-FAIL-CLOSED",
            "rule_name": "Safety Policy Failure",
            "status": "BLOCKED",
            "severity": "CRITICAL",
            "message": reason,
            "guideline": "Fail-closed safety invariant",
        }
        return {
            "compliance_status": "BLOCKED",
            "can_proceed": False,
            "triggered_rules": [rule],
            "primary_rule": rule,
            "total_rules_checked": rules_checked,
            "agent": "ComplianceGuardrailAgent",
        }

    def evaluate(self, risk_result: dict) -> dict[str, Any]:
        """Evaluate surgical action against validated compliance rules (fail-closed on errors)."""
        if not self._rules:
            return self._fail_closed_result("No validated compliance rules loaded.")

        if not isinstance(risk_result, dict) or "risk_score" not in risk_result:
            return self._fail_closed_result("Missing risk_score in risk_result.", len(self._rules))

        raw_risk = risk_result["risk_score"]
        if isinstance(raw_risk, bool) or not isinstance(raw_risk, (int, float)) or not math.isfinite(float(raw_risk)):
            return self._fail_closed_result("Non-finite risk_score rejected.", len(self._rules))
        risk_score = float(raw_risk)
        if risk_score < 0.0 or risk_score > 1.0:
            return self._fail_closed_result("Out-of-range risk_score rejected.", len(self._rules))

        structures = risk_result.get("affected_structures", [])
        if not isinstance(structures, list):
            return self._fail_closed_result("Invalid affected_structures list.", len(self._rules))

        triggered: list[dict[str, Any]] = []

        for rule in self._rules:
            rule_id = rule["rule_id"]
            method = rule["method_name"]
            status = rule["status"]
            try:
                condition_fn = getattr(self, method)
                if condition_fn(risk_score, structures):
                    triggered.append({
                        "rule_id": rule_id,
                        "rule_name": rule["name"],
                        "status": status,
                        "severity": rule["severity"],
                        "message": rule["message"],
                        "guideline": rule["guideline"],
                    })
                    if status == "BLOCKED":
                        log.warning(
                            "Compliance BLOCKED",
                            extra={
                                "rule_id": rule_id,
                                "risk_score": risk_score,
                                "structures": len(structures),
                            },
                        )
                        break
            except Exception as exc:
                log.error(
                    "Rule evaluation error — failing closed",
                    extra={"rule_id": rule_id, "error": str(exc)},
                )
                return self._fail_closed_result(
                    f"Rule {rule_id} evaluation error: {exc}", len(self._rules)
                )

        if not triggered:
            return self._fail_closed_result(
                "No compliance rule matched; failing closed.", len(self._rules)
            )

        priority = {"BLOCKED": 0, "FLAGGED": 1, "ADVISORY": 2, "APPROVED": 3}
        triggered.sort(key=lambda r: priority.get(r["status"], 99))
        overall = triggered[0]["status"]

        return {
            "compliance_status": overall,
            "can_proceed": overall != "BLOCKED",
            "triggered_rules": triggered,
            "primary_rule": triggered[0],
            "total_rules_checked": len(self._rules),
            "agent": "ComplianceGuardrailAgent",
        }
