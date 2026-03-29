"""
Agent 1: Input Agent
Accepts patient scan data and prepares structured anatomical data.
"""
from datetime import datetime


class InputAgent:
    """
    Processes raw patient input (mock DICOM-like data) and
    normalizes it into a structured format for downstream agents.
    """

    ORGAN_DEFAULTS = {
        "liver": {
            "dimensions": {"width": 2.8, "height": 1.6, "depth": 2.2},
            "base_risk_multiplier": 1.0,
            "vascular_density": "high",
        },
        "brain": {
            "dimensions": {"width": 1.4, "height": 1.6, "depth": 1.8},
            "base_risk_multiplier": 1.8,
            "vascular_density": "very_high",
        },
        "kidney": {
            "dimensions": {"width": 1.0, "height": 1.8, "depth": 0.8},
            "base_risk_multiplier": 1.2,
            "vascular_density": "medium",
        },
    }

    COMORBIDITY_RISK = {
        "hypertension": 0.15,
        "diabetes": 0.2,
        "mild_anemia": 0.1,
        "anticoagulant_therapy": 0.35,
        "obesity": 0.12,
        "renal_failure": 0.25,
    }

    def process(self, raw_data: dict) -> dict:
        """
        Input: raw patient data dict
        Output: structured patient profile
        """
        organ = raw_data.get("organ", "liver").lower()
        age = raw_data.get("age", 50)
        comorbidities = raw_data.get("comorbidities", [])
        scan_metadata = raw_data.get("scan_metadata", {})

        # Compute cumulative comorbidity risk
        comorbidity_risk = sum(
            self.COMORBIDITY_RISK.get(c, 0.05) for c in comorbidities
        )

        # Age-based risk factor
        age_risk = 0.0
        if age > 65:
            age_risk = 0.2
        elif age > 50:
            age_risk = 0.1

        organ_config = self.ORGAN_DEFAULTS.get(organ, self.ORGAN_DEFAULTS["liver"])

        structured = {
            "patient_id": raw_data.get("patient_id", "UNKNOWN"),
            "organ": organ,
            "age": age,
            "comorbidities": comorbidities,
            "organ_config": organ_config,
            "patient_risk_profile": {
                "comorbidity_risk": round(comorbidity_risk, 3),
                "age_risk": age_risk,
                "baseline_risk": round(
                    organ_config["base_risk_multiplier"] * 0.05
                    + comorbidity_risk
                    + age_risk,
                    3,
                ),
            },
            "scan_metadata": {
                "resolution": scan_metadata.get("resolution", "1.0mm"),
                "modality": scan_metadata.get("modality", "CT"),
                "processed_at": datetime.utcnow().isoformat() + "Z",
                "quality": "acceptable",
            },
            "agent": "InputAgent",
            "status": "processed",
        }

        return structured
