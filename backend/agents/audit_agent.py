"""
Agent 7: Audit Agent
Logs every step of the surgical decision workflow for full traceability.
Produces auditable decision history for compliance review.
"""
from datetime import datetime


class AuditAgent:
    """
    Records every agent decision and action in an immutable audit trail.
    Provides structured log entries for compliance and review.
    """

    def log_action(
        self,
        action: dict,
        risk_result: dict,
        compliance_result: dict,
        explanation: dict,
        session_id: str,
        action_number: int,
    ) -> dict:
        """
        Create a complete, structured audit log entry for a surgical action.
        """
        timestamp = datetime.utcnow().isoformat() + "Z"

        entry = {
            "entry_id": f"{session_id}-{action_number:04d}",
            "session_id": session_id,
            "action_number": action_number,
            "timestamp": timestamp,

            # User Action
            "action": {
                "type": action.get("type", "incision"),
                "coordinates": {
                    "x": round(action["x"], 4),
                    "y": round(action["y"], 4),
                    "z": round(action["z"], 4),
                },
            },

            # Agent Pipeline Results
            "risk_analysis": {
                "agent": "RiskAnalysisAgent",
                "risk_score": risk_result["risk_score"],
                "risk_level": risk_result["risk_level"],
                "structures_affected": len(risk_result["affected_structures"]),
                "structures_violated": risk_result.get("structures_violated", 0),
                "bleeding_risk": risk_result["component_risks"]["bleeding_risk"],
                "nerve_damage_risk": risk_result["component_risks"]["nerve_damage_risk"],
                "complication_probability": risk_result["component_risks"]["complication_probability"],
            },

            "compliance_decision": {
                "agent": "ComplianceGuardrailAgent",
                "status": compliance_result["compliance_status"],
                "can_proceed": compliance_result["can_proceed"],
                "primary_rule_id": (
                    compliance_result["primary_rule"]["rule_id"]
                    if compliance_result.get("primary_rule")
                    else None
                ),
                "primary_rule_name": (
                    compliance_result["primary_rule"]["rule_name"]
                    if compliance_result.get("primary_rule")
                    else None
                ),
                "total_rules_triggered": len(compliance_result.get("triggered_rules", [])),
            },

            "explanation_summary": {
                "agent": "ExplainabilityAgent",
                "primary_explanation": explanation.get("primary_explanation", ""),
                "safer_alternatives_count": len(
                    explanation.get("safer_alternatives", [])
                ),
            },

            # Outcome
            "outcome": self._determine_outcome(compliance_result, risk_result),
        }

        return entry

    def _determine_outcome(self, compliance: dict, risk: dict) -> dict:
        status = compliance["compliance_status"]
        risk_level = risk["risk_level"]

        if status == "BLOCKED":
            return {
                "result": "ACTION_BLOCKED",
                "clinical_significance": "HIGH",
                "notes": "Action prevented by compliance guardrail. Surgeon must select alternative approach.",
            }
        elif status == "FLAGGED":
            return {
                "result": "ACTION_FLAGGED_PROCEED_WITH_CAUTION",
                "clinical_significance": "MODERATE",
                "notes": "Action permitted under enhanced monitoring and team review.",
            }
        elif status == "ADVISORY":
            return {
                "result": "ACTION_PROCEEDED_WITH_ADVISORY",
                "clinical_significance": "LOW",
                "notes": "Standard precautions applied.",
            }
        else:
            return {
                "result": "ACTION_APPROVED",
                "clinical_significance": "MINIMAL",
                "notes": "Action within safe parameters.",
            }

    def generate_session_summary(
        self, audit_log: list, session_id: str
    ) -> dict:
        """Summarize the full session for report generation."""
        if not audit_log:
            return {"session_id": session_id, "total_actions": 0}

        blocked = [e for e in audit_log if e["compliance_decision"]["status"] == "BLOCKED"]
        flagged = [e for e in audit_log if e["compliance_decision"]["status"] == "FLAGGED"]
        approved = [e for e in audit_log if e["compliance_decision"]["status"] == "APPROVED"]
        advisory = [e for e in audit_log if e["compliance_decision"]["status"] == "ADVISORY"]

        risk_scores = [e["risk_analysis"]["risk_score"] for e in audit_log]
        avg_risk = sum(risk_scores) / len(risk_scores) if risk_scores else 0

        return {
            "session_id": session_id,
            "total_actions": len(audit_log),
            "actions_blocked": len(blocked),
            "actions_flagged": len(flagged),
            "actions_approved": len(approved) + len(advisory),
            "compliance_violation_rate": round(
                len(blocked) / len(audit_log) if audit_log else 0, 3
            ),
            "average_risk_score": round(avg_risk, 3),
            "peak_risk_score": round(max(risk_scores, default=0), 3),
            "safety_summary": self._safety_summary(blocked, flagged, avg_risk),
        }

    def _safety_summary(self, blocked, flagged, avg_risk) -> str:
        if len(blocked) >= 3:
            return "POOR — Multiple high-risk actions blocked. Significant technique refinement required."
        elif len(blocked) >= 1 or len(flagged) >= 3:
            return "MARGINAL — Safety guardrails engaged. Review approach strategy."
        elif avg_risk > 0.4:
            return "ACCEPTABLE — Risk within manageable range. Standard monitoring sufficient."
        else:
            return "GOOD — Surgical technique demonstrates sound anatomical awareness."
