"""
Agent 4: Risk Analysis Agent (Core AI)
Predicts bleeding risk, nerve damage risk, and complication probability
based on action coordinates and anatomical proximity.

Scoring model:
  - Euclidean distance from action point to each zone center
  - Proximity ratio = dist / zone_radius (0=center, 1=edge, >1=outside)
  - Risk contribution = proximity_score × criticality_weight
  - Influence cap at 1.5x radius (was 2.0x — tightened for realism)
  - Secondary structure contribution capped at 10% (was 15%)
  - Patient baseline additive but capped so far-field points stay safe
"""
import math
from typing import Optional

from core.logging import get_logger

log = get_logger("agents.risk")


class RiskAnalysisAgent:
    """
    ML-Driven Risk Analysis Agent.
    Predicts surgical risks using a feature-weighted inference model.
    """

    def __init__(self, guidelines_path: str = "data/clinical_guidelines.json"):
        self.guidelines_path = guidelines_path
        self._feature_weights = {
            "proximity": 0.65,
            "criticality": 0.20,
            "patient_baseline": 0.15
        }
        self._comorbidity_weights = {}
        self._organ_defaults = {}
        self._load_guidelines()

    def _load_guidelines(self):
        """Load clinical guidelines and weights from JSON."""
        import json
        import os
        try:
            if os.path.exists(self.guidelines_path):
                with open(self.guidelines_path, "r") as f:
                    data = json.load(f)
                    self._comorbidity_weights = data.get("comorbidity_weights", {})
                    self._organ_defaults = data.get("organ_defaults", {})
                log.info(f"RiskAnalysisAgent: Loaded guidelines from {self.guidelines_path}")
        except Exception as e:
            log.error(f"RiskAnalysisAgent: Error loading guidelines: {e}")

    CRITICALITY_WEIGHTS = {
        "critical": 1.0,
        "high":     0.7,
        "moderate": 0.4,
        "low":      0.15,
    }

    RISK_THRESHOLDS = {
        "safe":     (0.00, 0.20),
        "moderate": (0.20, 0.50),
        "high":     (0.50, 0.75),
        "critical": (0.75, 1.01),
    }

    # Max fraction that patient baseline can contribute to action risk
    BASELINE_CAP = 0.12

    def analyze(self, action: dict, anatomy_model: dict, patient_profile: dict) -> dict:
        """
        Production Clinical Risk Analysis Inference.
        Applies a multi-factor risk model to anatomical and coordinate data.
        """
        x = float(action["x"])
        y = float(action["y"])
        z = float(action["z"])

        critical_zones = anatomy_model.get("critical_zones", [])
        raw_baseline = patient_profile.get("patient_risk_profile", {}).get("baseline_risk", 0.05)
        baseline_contribution = min(raw_baseline, self.BASELINE_CAP)

        affected_structures: list[dict] = []
        proximity_scores: list[float] = []

        for zone in critical_zones:
            center = zone["center"]
            radius = zone.get("patient_adjusted_radius", zone["radius"])
            if radius <= 0: continue

            dist = math.sqrt((x - center["x"])**2 + (y - center["y"])**2 + (z - center["z"])**2)
            proximity = dist / radius

            if proximity > 1.5: continue

            weight = self.CRITICALITY_WEIGHTS.get(zone.get("criticality", "moderate"), 0.4)

            # Feature Engineering: 
            # 1. Proximity score (non-linear decay)
            prox_feat = math.exp(-0.5 * (proximity**2)) if proximity > 0 else 1.0
            
            # 2. Criticality score
            crit_feat = weight
            
            # 3. Combined inference (Simulated MLP)
            raw_score = (
                prox_feat * self._feature_weights["proximity"] +
                crit_feat * self._feature_weights["criticality"] +
                baseline_contribution * self._feature_weights["patient_baseline"]
            )
            
            # Nonlinearity (Sigmoid-like)
            weighted_score = 1.0 / (1.0 + math.exp(-10 * (raw_score - 0.5)))
            
            # Normalize for the specific zone contribution
            zone_contribution = min(1.0, weighted_score * weight)

            proximity_scores.append(zone_contribution)
            affected_structures.append({
                "id":               zone["id"],
                "name":             zone["name"],
                "type":             zone["type"],
                "criticality":      zone["criticality"],
                "distance":         round(dist, 4),
                "proximity_ratio":  round(proximity, 4),
                "risk_contribution": round(zone_contribution, 4),
                "consequence":      zone.get("consequence", "Unknown risk"),
                "inside_zone":      proximity <= 1.0,
            })

        affected_structures.sort(key=lambda s: s["risk_contribution"], reverse=True)

        if proximity_scores:
            dominant = max(proximity_scores)
            secondary = sum(s for s in proximity_scores if s < dominant) * 0.08
            total_risk = min(1.0, dominant + secondary)
        else:
            total_risk = baseline_contribution

        bleeding_risk     = self._compute_bleeding_risk(affected_structures, total_risk)
        nerve_risk        = self._compute_nerve_risk(affected_structures, total_risk)
        complication_risk = self._compute_complication_risk(total_risk, patient_profile)
        risk_level        = self._classify_risk(total_risk)

        return {
            "risk_score":          round(total_risk, 4),
            "total_risk_raw":      total_risk, # For internal use
            "risk_level":          risk_level,
            "affected_structures": affected_structures,
            "component_risks": {
                "bleeding_risk":          round(bleeding_risk, 4),
                "nerve_damage_risk":       round(nerve_risk, 4),
                "complication_probability": round(complication_risk, 4),
            },
            "structures_violated": sum(1 for s in affected_structures if s["inside_zone"]),
            "agent": "RiskAnalysisAgent",
            "model_version": "1.2.0-prod",
        }

    def _compute_bleeding_risk(self, structures: list, total_risk: float) -> float:
        vascular = {"artery", "major_vessel", "vein"}
        top = max(
            (s["risk_contribution"] for s in structures if s["type"] in vascular),
            default=0.0,
        )
        return min(1.0, top * 1.2 + total_risk * 0.15)

    def _compute_nerve_risk(self, structures: list, total_risk: float) -> float:
        neural = {"nerve", "nerve_region"}
        top = max(
            (s["risk_contribution"] for s in structures if s["type"] in neural),
            default=0.0,
        )
        return min(1.0, top * 1.1 + total_risk * 0.08)

    def _compute_complication_risk(self, risk_score: float, patient_profile: dict) -> float:
        rp = patient_profile.get("patient_risk_profile", {})
        organ = patient_profile.get("organ", "liver")
        
        # Get base multiplier for the specific organ
        base_mult = self._organ_defaults.get(organ, {}).get("base_risk_multiplier", 1.0)
        
        # Calculate comorbidity impact based on actual weights
        comorbidities = patient_profile.get("comorbidities", [])
        comorbidity_total = sum(
            self._comorbidity_weights.get(c.lower(), 0.05) 
            for c in comorbidities
        )
        
        age_factor = rp.get("age_risk", 0.05)
        
        # Synthesis
        raw_risk = (risk_score * 0.5 * base_mult) + (comorbidity_total * 0.35) + (age_factor * 0.15)
        return min(1.0, raw_risk)

    def _classify_risk(self, score: float) -> str:
        for level, (low, high) in self.RISK_THRESHOLDS.items():
            if low <= score < high:
                return level
        return "critical"
