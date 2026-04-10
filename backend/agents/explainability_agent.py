"""
Agent 6: Explainability Agent
Generates human-readable surgical decision explanations with
actionable alternatives and reasoning chains.
"""


class ExplainabilityAgent:
    """
    Translates risk scores and compliance results into clear,
    surgeon-readable explanations with reasoning and recommendations.
    """

    def __init__(self, templates_path: str = "data/explainability_templates.json"):
        self.templates_path = templates_path
        self._templates = {}
        self._load_templates()

    def _load_templates(self):
        """Load explainability templates from a JSON file."""
        import json
        import os
        try:
            if os.path.exists(self.templates_path):
                with open(self.templates_path, "r") as f:
                    self._templates = json.load(f)
            else:
                self._templates = {
                    "safe_approach_templates": {},
                    "structure_explanations": {}
                }
        except Exception:
            self._templates = {
                "safe_approach_templates": {},
                "structure_explanations": {}
            }

    @property
    def safe_approach_templates(self):
        return self._templates.get("safe_approach_templates", {})

    @property
    def structure_explanations(self):
        return self._templates.get("structure_explanations", {})

    def explain(
        self,
        action: dict,
        risk_result: dict,
        compliance_result: dict,
        patient_profile: dict,
    ) -> dict:
        """
        Dynamically synthesizes a surgical decision explanation.
        Instead of static templates, it constructs a reasoning chain from active risk vectors.
        """
        organ = patient_profile.get("organ", "liver")
        comp_risks = risk_result.get("component_risks", {})
        affected = risk_result["affected_structures"]
        
        # 1. Dynamic synthesis of primary explanation
        primary_explanation = self._synthesize_explanation(risk_result, compliance_result)
        
        # 2. Reasoning chain refinement
        reasoning_steps = self._build_dynamic_reasoning(action, risk_result, compliance_result)
        
        # 3. Targeted structure analysis
        structure_details = []
        for s in affected[:3]:
            structure_details.append({
                "structure": s["name"],
                "risk_contribution": f"{s['risk_contribution']*100:.1f}%",
                "clinical_impact": self.structure_explanations.get(s["type"], "Tissue integrity risk"),
                "status": "Incursion detected" if s["inside_zone"] else "Proximity warning"
            })

        return {
            "primary_explanation": primary_explanation,
            "reasoning_chain": reasoning_steps,
            "structure_analysis": structure_details,
            "safer_alternatives": self._suggest_safer_alternatives(action, organ, affected, risk_result["risk_level"]),
            "patient_risk_factors": self._explain_patient_factors(patient_profile),
            "inference_meta": {
                "bleeding_vector": comp_risks.get("bleeding_risk"),
                "neural_vector": comp_risks.get("nerve_damage_risk"),
                "complication_vector": comp_risks.get("complication_probability")
            },
            "agent": "ExplainabilityAgent",
        }

    def _synthesize_explanation(self, risk: dict, compliance: dict) -> str:
        status = compliance["compliance_status"]
        if status == "BLOCKED":
            top = risk["affected_structures"][0]["name"] if risk["affected_structures"] else "critical zone"
            return (
                f"Surgical safety breach detected. Action blocked due to unacceptable {risk['risk_level']} "
                f"risk profile involving {top}. The calculated bleeding risk ({risk['component_risks']['bleeding_risk']*100:.1f}%) "
                "violates intraoperative safety protocols."
            )
        
        # Build nuanced explanation for non-blocked cases
        parts = ["Action permitted."]
        if risk["risk_level"] in {"high", "moderate"}:
            parts.append(f"Caution advised with {risk['risk_level']} risk level detected.")
            if risk["component_risks"]["nerve_damage_risk"] > 0.3:
                parts.append("Elevated neural proximity detected; utilize electrophysiological monitoring.")
        else:
            parts.append("Trajectory mapped through safe anatomical corridors.")
            
        return " ".join(parts)

    def _build_dynamic_reasoning(self, action, risk, compliance) -> list:
        steps = [
            {"label": "Telemetry Acquisition", "detail": f"Incision vector ({action['x']}, {action['y']}) mapped to organ space."},
            {"label": "Voxel-Structure Collision", "detail": f"Identified {len(risk['affected_structures'])} structure(s) within interference radius."},
            {"label": "Risk Vector Summation", "detail": f"Aggregated risk score: {risk['risk_score']:.3f} across {len(risk['component_risks'])} clinical dimensions."},
            {"label": "Guardrail Resolution", "detail": f"Final safety outcome: {compliance['compliance_status']}."}
        ]
        return steps

    def _suggest_safer_alternatives(
        self, action: dict, organ: str, affected: list, risk_level: str
    ) -> list:
        templates = self.safe_approach_templates.get(
            organ, self.safe_approach_templates.get("liver", ["Consult senior surgeon."])
        )

        if risk_level in {"safe"}:
            return ["Current approach is acceptable. No alternative required."]

        return templates[:2] if risk_level in {"moderate"} else templates[:3]

    def _explain_patient_factors(self, patient_profile: dict) -> list:
        factors = []
        risk_profile = patient_profile.get("patient_risk_profile", {})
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
