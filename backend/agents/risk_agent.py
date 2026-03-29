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


class RiskAnalysisAgent:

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
    # Prevents comorbidities from escalating safe-zone actions to moderate
    BASELINE_CAP = 0.12

    def analyze(self, action: dict, anatomy_model: dict, patient_profile: dict) -> dict:
        x = float(action["x"])
        y = float(action["y"])
        z = float(action["z"])

        # Guard: should be caught by API layer, but defend in depth
        if not (math.isfinite(x) and math.isfinite(y) and math.isfinite(z)):
            raise ValueError(f"Non-finite coordinates: ({x}, {y}, {z})")

        critical_zones = anatomy_model.get("critical_zones", [])
        raw_baseline = patient_profile.get("patient_risk_profile", {}).get("baseline_risk", 0.05)
        # Cap baseline contribution so it doesn't dominate far-field actions
        baseline_contribution = min(raw_baseline, self.BASELINE_CAP)

        affected_structures: list[dict] = []
        proximity_scores: list[float] = []

        for zone in critical_zones:
            center = zone["center"]
            radius = zone.get("patient_adjusted_radius", zone["radius"])
            if radius <= 0:
                continue

            dist = math.sqrt(
                (x - center["x"]) ** 2 +
                (y - center["y"]) ** 2 +
                (z - center["z"]) ** 2
            )
            proximity = dist / radius  # 0=center, 1=edge, >1=outside

            # Tightened influence radius: 1.5x (was 2.0x)
            if proximity > 1.5:
                continue

            criticality_weight = self.CRITICALITY_WEIGHTS.get(
                zone.get("criticality", "moderate"), 0.4
            )

            # Piecewise proximity score
            if proximity <= 1.0:
                # Inside or at edge: high score, slightly reduced toward edge
                prox_score = 1.0 - (proximity * 0.25)
            else:
                # Outside but within influence band: rapid decay
                prox_score = max(0.0, 0.75 - (proximity - 1.0) * 1.5)

            weighted_score = prox_score * criticality_weight

            proximity_scores.append(weighted_score)
            affected_structures.append({
                "id":               zone["id"],
                "name":             zone["name"],
                "type":             zone["type"],
                "criticality":      zone["criticality"],
                "distance":         round(dist, 4),
                "proximity_ratio":  round(proximity, 4),
                "risk_contribution": round(weighted_score, 4),
                "consequence":      zone.get("consequence", "Unknown risk"),
                "inside_zone":      proximity <= 1.0,
            })

        # Sort descending by contribution
        affected_structures.sort(key=lambda s: s["risk_contribution"], reverse=True)

        # Aggregate: dominant zone + capped secondary contributions
        if proximity_scores:
            sorted_scores = sorted(proximity_scores, reverse=True)
            dominant = sorted_scores[0]
            # Secondary zones: max 10% additive contribution total
            secondary = sum(sorted_scores[1:]) * 0.10
            base_action_risk = min(1.0, dominant + secondary)
        else:
            base_action_risk = 0.0

        # Add capped patient baseline
        total_risk = min(1.0, base_action_risk + baseline_contribution)

        bleeding_risk     = self._compute_bleeding_risk(affected_structures, total_risk)
        nerve_risk        = self._compute_nerve_risk(affected_structures, total_risk)
        complication_risk = self._compute_complication_risk(total_risk, patient_profile)
        risk_level        = self._classify_risk(total_risk)

        return {
            "risk_score":          round(total_risk, 4),
            "risk_level":          risk_level,
            "affected_structures": affected_structures,
            "component_risks": {
                "bleeding_risk":          round(bleeding_risk, 4),
                "nerve_damage_risk":       round(nerve_risk, 4),
                "complication_probability": round(complication_risk, 4),
            },
            "structures_violated": sum(1 for s in affected_structures if s["inside_zone"]),
            "agent": "RiskAnalysisAgent",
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
        comorbidity = rp.get("comorbidity_risk", 0.0)
        age_factor  = rp.get("age_risk", 0.0)
        return min(1.0, risk_score * 0.55 + comorbidity * 0.30 + age_factor * 0.10)

    def _classify_risk(self, score: float) -> str:
        for level, (low, high) in self.RISK_THRESHOLDS.items():
            if low <= score < high:
                return level
        return "critical"
