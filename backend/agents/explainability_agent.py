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

    SAFE_APPROACH_TEMPLATES = {
        "liver": [
            "Consider anterior approach through the hepatic parenchyma medial to the falciform ligament",
            "Approach from the inferior surface, avoiding the hepatic hilum",
            "Use ultrasound-guided portal mapping to identify a safe trajectory",
            "Consider laparoscopic access via the left lobe for improved visualization",
        ],
        "brain": [
            "Re-route approach through the sulcal corridor to minimize cortical disruption",
            "Consider stereotactic frame-based approach with sub-centimeter precision targeting",
            "Awake craniotomy may allow real-time eloquent area mapping",
            "Intraoperative MRI-guided navigation recommended for deep lesion access",
        ],
        "kidney": [
            "Retroperitoneal approach offers better vessel control and reduced organ mobilization",
            "Robotic-assisted partial nephrectomy allows superior precision near the hilum",
            "Consider percutaneous approach for collecting system access",
        ],
    }

    STRUCTURE_EXPLANATIONS = {
        "artery": "Arteries carry oxygenated blood under high pressure. Inadvertent injury causes rapid, life-threatening hemorrhage.",
        "major_vessel": "Major vessels carry large volumes of blood. Injury results in catastrophic, potentially fatal blood loss within minutes.",
        "vein": "Venous injury causes sustained blood loss and risk of air embolism.",
        "nerve": "Nerve injury may cause permanent sensory or motor deficits that cannot be surgically reversed.",
        "nerve_region": "Neural tissue damage in eloquent cortex causes irreversible functional deficits.",
        "duct": "Ductal injury leads to chemical peritonitis, biliary leak, or urinary fistula requiring complex reoperation.",
    }

    def explain(
        self,
        action: dict,
        risk_result: dict,
        compliance_result: dict,
        patient_profile: dict,
    ) -> dict:
        """Generate a comprehensive explanation of the surgical decision."""

        organ = patient_profile.get("organ", "liver")
        risk_score = risk_result["risk_score"]
        risk_level = risk_result["risk_level"]
        affected = risk_result["affected_structures"]
        compliance_status = compliance_result["compliance_status"]

        # Build reasoning chain
        reasoning_steps = self._build_reasoning_chain(
            action, risk_score, risk_level, affected, compliance_result
        )

        # Generate primary explanation
        primary_explanation = self._generate_primary_explanation(
            risk_level, compliance_status, affected
        )

        # Affected structure explanations
        structure_details = []
        for s in affected[:3]:  # Top 3 most relevant
            structure_details.append({
                "structure": s["name"],
                "why_dangerous": self.STRUCTURE_EXPLANATIONS.get(
                    s["type"], "Damage to this structure carries significant clinical risk."
                ),
                "distance": f"{s['distance']:.3f} units from incision",
                "severity": s["criticality"],
            })

        # Generate safer alternative
        safer_alternatives = self._suggest_safer_alternatives(
            action, organ, affected, risk_level
        )

        # Risk factors from patient
        patient_factors = self._explain_patient_factors(patient_profile)

        return {
            "primary_explanation": primary_explanation,
            "reasoning_chain": reasoning_steps,
            "structure_analysis": structure_details,
            "safer_alternatives": safer_alternatives,
            "patient_risk_factors": patient_factors,
            "action_summary": (
                f"Simulated {action.get('type', 'incision')} at "
                f"coordinates ({action['x']:.3f}, {action['y']:.3f}, {action['z']:.3f}). "
                f"Risk level: {risk_level.upper()}. Compliance: {compliance_status}."
            ),
            "agent": "ExplainabilityAgent",
        }

    def _build_reasoning_chain(
        self, action, risk_score, risk_level, affected, compliance_result
    ) -> list:
        steps = [
            {
                "step": 1,
                "label": "Action Registered",
                "detail": f"Surgical action at ({action['x']:.3f}, {action['y']:.3f}, {action['z']:.3f}) captured by Simulation Agent.",
            },
            {
                "step": 2,
                "label": "Proximity Analysis",
                "detail": f"Risk Analysis Agent identified {len(affected)} nearby anatomical structure(s).",
            },
            {
                "step": 3,
                "label": "Risk Score Computed",
                "detail": f"Composite risk score of {risk_score:.2f} computed using distance-weighted criticality model.",
            },
            {
                "step": 4,
                "label": "Compliance Evaluation",
                "detail": f"Compliance Guardrail Agent evaluated {compliance_result['total_rules_checked']} safety rules. Result: {compliance_result['compliance_status']}.",
            },
        ]

        if compliance_result.get("primary_rule"):
            rule = compliance_result["primary_rule"]
            steps.append({
                "step": 5,
                "label": "Primary Rule Triggered",
                "detail": f"Rule {rule['rule_id']} — {rule['rule_name']}: {rule['message']}",
            })

        return steps

    def _generate_primary_explanation(
        self, risk_level: str, compliance_status: str, affected: list
    ) -> str:
        if compliance_status == "BLOCKED":
            top = affected[0] if affected else None
            structure_name = top["name"] if top else "a critical structure"
            return (
                f"This action has been blocked by the Compliance Guardrail Agent. "
                f"The incision trajectory passes through or near {structure_name}, "
                f"which presents an unacceptable patient safety risk. "
                f"Proceeding with this action would violate mandatory surgical safety protocols."
            )
        elif compliance_status == "FLAGGED":
            top = affected[0] if affected else None
            structure_name = top["name"] if top else "sensitive tissue"
            return (
                f"This action has been flagged for surgeon review. "
                f"High proximity to {structure_name} has been detected. "
                f"The Compliance Guardrail Agent recommends immediate team consultation before proceeding."
            )
        elif compliance_status == "ADVISORY":
            return (
                "This action carries moderate risk. Standard precautions are sufficient, "
                "but team awareness and documentation are recommended. "
                "No critical structures are immediately threatened."
            )
        else:
            return (
                "This action is within safe operating parameters. "
                "All compliance rules are satisfied. The incision trajectory avoids "
                "critical anatomical structures. Proceed with standard technique."
            )

    def _suggest_safer_alternatives(
        self, action: dict, organ: str, affected: list, risk_level: str
    ) -> list:
        templates = self.SAFE_APPROACH_TEMPLATES.get(
            organ, self.SAFE_APPROACH_TEMPLATES["liver"]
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
