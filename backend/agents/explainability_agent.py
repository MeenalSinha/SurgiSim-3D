"""
Agent 6: Explainability Agent
Generates canonical, versioned explanations aligned with ExplanationPanel.jsx and contracts.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

_DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data"


class ExplainabilityAgent:
    """
    Translates risk scores and compliance results into canonical,
    UI-compatible explanations without contradicting blocked decisions.
    """

    SCHEMA_VERSION = "1.0.0"

    def __init__(self, templates_path: Optional[str | Path] = None) -> None:
        self.templates_path = (
            Path(templates_path) if templates_path else (_DEFAULT_DATA_DIR / "explainability_templates.json")
        )
        self._templates: dict[str, Any] = {}
        self._load_templates()

    def _load_templates(self) -> None:
        if self.templates_path.exists() and self.templates_path.is_file():
            self._templates = json.loads(self.templates_path.read_text(encoding="utf-8"))
        else:
            self._templates = {"safe_approach_templates": {}, "structure_explanations": {}}

    @property
    def safe_approach_templates(self) -> dict[str, list[str]]:
        return self._templates.get("safe_approach_templates", {})

    @property
    def structure_explanations(self) -> dict[str, str]:
        return self._templates.get("structure_explanations", {})

    def explain(
        self,
        action: dict,
        risk_result: dict,
        compliance_result: dict,
        patient_profile: dict,
    ) -> dict[str, Any]:
        organ = patient_profile.get("organ", "liver")
        comp_risks = risk_result.get("component_risks", {})
        affected = risk_result.get("affected_structures", [])
        action_type = action.get("type", "incision")

        primary_explanation = self._synthesize_explanation(risk_result, compliance_result)
        action_summary = (
            f"{action_type.upper()} at ({action['x']:.2f}, {action['y']:.2f}, {action['z']:.2f}) "
            f"on {organ} -> {compliance_result['compliance_status']} "
            f"(risk={risk_result['risk_score']:.2f})"
        )
        reasoning_steps = self._build_dynamic_reasoning(action, risk_result, compliance_result)

        structure_details: list[dict[str, Any]] = []
        for s in affected[:3]:
            impact = self.structure_explanations.get(
                s["type"], s.get("consequence", "Tissue integrity risk")
            )
            dist_str = f"{float(s['distance']):.2f} units"
            sev = str(s.get("criticality", "moderate")).lower()
            if sev not in {"critical", "high", "moderate", "low"}:
                sev = "moderate"
            structure_details.append({
                "structure": s["name"],
                "why_dangerous": s.get("consequence") or impact,
                "distance": dist_str,
                "severity": sev,
                "risk_contribution": f"{s['risk_contribution'] * 100:.1f}%",
                "clinical_impact": impact,
                "status": "Incursion detected" if s.get("inside_zone") else "Proximity warning",
            })

        reason_codes = [r["rule_id"] for r in compliance_result.get("triggered_rules", [])]

        return {
            "schema_version": self.SCHEMA_VERSION,
            "primary_explanation": primary_explanation,
            "action_summary": action_summary,
            "reasoning_chain": reasoning_steps,
            "structure_analysis": structure_details,
            "safer_alternatives": self._suggest_safer_alternatives(
                organ, risk_result["risk_level"], compliance_result["compliance_status"]
            ),
            "patient_risk_factors": self._explain_patient_factors(patient_profile),
            "risk_context": {
                "risk_score": risk_result["risk_score"],
                "risk_level": risk_result["risk_level"],
                "structures_violated": risk_result.get("structures_violated", 0),
            },
            "compliance_context": {
                "compliance_status": compliance_result["compliance_status"],
                "can_proceed": compliance_result["can_proceed"],
                "primary_rule": compliance_result.get("primary_rule"),
            },
            "reason_codes": reason_codes,
            "inference_meta": {
                "bleeding_vector": comp_risks.get("bleeding_risk"),
                "neural_vector": comp_risks.get("nerve_damage_risk"),
                "complication_vector": comp_risks.get("complication_probability"),
            },
            "agent": "ExplainabilityAgent",
        }

    def _synthesize_explanation(self, risk: dict, compliance: dict) -> str:
        status = compliance["compliance_status"]
        if status == "BLOCKED":
            top = (
                risk["affected_structures"][0]["name"]
                if risk.get("affected_structures")
                else "critical safety policy"
            )
            bleeding_pct = risk.get("component_risks", {}).get("bleeding_risk", 0.0) * 100.0
            return (
                f"Surgical safety breach detected. Action blocked due to {risk['risk_level']} "
                f"risk profile involving {top} (bleeding risk {bleeding_pct:.1f}%)."
            )

        parts = ["Action analytically permitted."]
        if risk["risk_level"] in {"high", "moderate"}:
            parts.append(f"Caution advised with {risk['risk_level']} risk level detected.")
            if risk.get("component_risks", {}).get("nerve_damage_risk", 0.0) > 0.3:
                parts.append("Elevated neural proximity detected; utilize monitoring.")
        else:
            parts.append("Trajectory mapped through safe anatomical corridors.")
        return " ".join(parts)

    def _build_dynamic_reasoning(self, action: dict, risk: dict, compliance: dict) -> list[dict[str, Any]]:
        return [
            {
                "step": 1,
                "label": "Telemetry Acquisition",
                "detail": f"Action ({action['x']}, {action['y']}, {action['z']}) mapped to organ space.",
            },
            {
                "step": 2,
                "label": "Spatial Proximity Analysis",
                "detail": f"Identified {len(risk['affected_structures'])} structure(s) within interference radius.",
            },
            {
                "step": 3,
                "label": "Risk Vector Summation",
                "detail": f"Aggregated risk score: {risk['risk_score']:.3f} across {len(risk['component_risks'])} dimensions.",
            },
            {
                "step": 4,
                "label": "Guardrail Resolution",
                "detail": f"Analytical outcome: {compliance['compliance_status']}.",
            },
        ]

    def _suggest_safer_alternatives(self, organ: str, risk_level: str, compliance_status: str) -> list[str]:
        templates = self.safe_approach_templates.get(
            organ, self.safe_approach_templates.get("liver", ["Consult senior surgeon."])
        )
        if compliance_status == "BLOCKED":
            return templates[:3]
        if risk_level == "safe":
            return ["Current approach is acceptable. No alternative required."]
        return templates[:2] if risk_level == "moderate" else templates[:3]

    def _explain_patient_factors(self, patient_profile: dict) -> list[str]:
        factors: list[str] = []
        comorbidities = patient_profile.get("comorbidities", [])
        age = patient_profile.get("age", 50)

        if age > 65:
            factors.append(f"Age {age}: Elevated baseline surgical risk due to reduced physiological reserve.")
        if "hypertension" in comorbidities:
            factors.append("Hypertension: Increased intraoperative bleeding risk; ensure BP control before incision.")
        if "anticoagulant_therapy" in comorbidities:
            factors.append("Anticoagulant therapy: High bleeding risk; confirm reversal agent availability.")
        if "diabetes" in comorbidities:
            factors.append("Diabetes: Impaired wound healing; consider extended monitoring post-op.")
        if "mild_anemia" in comorbidities:
            factors.append("Mild anemia: Reduced hemoglobin reserve; blood products should be available.")

        if not factors:
            factors.append("No significant patient-specific risk modifiers identified.")
        return factors
