import os
import json
from datetime import datetime
from pathlib import Path
from core.logging import get_logger

logger = get_logger("agents.input")
_DEFAULT_GUIDELINES_PATH = str(Path(__file__).resolve().parent.parent / "data" / "clinical_guidelines.json")

class InputAgent:
    """
    Data-driven Input Normalization Agent.
    Normalizes patient data against clinical guideline datasets.
    """

    def __init__(self, guidelines_path: str = _DEFAULT_GUIDELINES_PATH):
        self.guidelines = self._load_guidelines(guidelines_path)
        self.organ_defaults = self.guidelines.get("organ_defaults", {})
        self.comorbidity_risk = self.guidelines.get("comorbidity_weights", {})

    def _load_guidelines(self, path: str) -> dict:
        try:
            if os.path.exists(path):
                with open(path, "r") as f:
                    return json.load(f)
            logger.warning(f"Guidelines not found at {path}")
            return {}
        except Exception as e:
            logger.error(f"Failed to load guidelines: {e}")
            return {}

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
            self.comorbidity_risk.get(c, 0.05) for c in comorbidities
        )

        # Age-based risk factor
        age_risk = 0.0
        if age > 65:
            age_risk = 0.2
        elif age > 50:
            age_risk = 0.1

        organ_config = self.organ_defaults.get(organ, self.organ_defaults.get("liver", {}))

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
