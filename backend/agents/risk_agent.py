"""
Agent 4: Risk Analysis Agent
Computes bleeding risk, nerve damage risk, and complication probability
using a configurable mathematical distance/proximity-based risk-scoring model.

Scoring model:
  - Euclidean distance from action point to each zone center
  - Proximity ratio = dist / zone_radius (0=center, 1=edge, >1=outside)
  - Risk contribution = sigmoid(weighted_proximity_and_criticality) * criticality_weight
  - Criticality weights and risk thresholds loaded & validated from risk_models.json
  - Patient baseline additive, capped so far-field points stay safe
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Optional

from core.logging import get_logger

log = get_logger("agents.risk")

_DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
_ALLOWED_CRITICALITIES = ("critical", "high", "moderate", "low")
_REQUIRED_LEVELS = ("safe", "moderate", "high", "critical")


def load_and_validate_risk_model(path: str | Path) -> tuple[dict[str, float], dict[str, tuple[float, float]]]:
    """Load and strictly validate criticality_weights and risk_thresholds from risk_models.json."""
    model_path = Path(path)
    if not model_path.exists() or not model_path.is_file():
        raise ValueError(f"Risk model configuration file missing: {model_path}")

    try:
        raw = json.loads(model_path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ValueError(f"Invalid JSON in risk model configuration {model_path}: {exc}") from exc

    if not isinstance(raw, dict):
        raise ValueError("Risk model configuration must be a JSON object")

    raw_weights = raw.get("criticality_weights")
    raw_thresholds = raw.get("risk_thresholds")
    if not isinstance(raw_weights, dict) or not isinstance(raw_thresholds, dict):
        raise ValueError("Risk model must define 'criticality_weights' and 'risk_thresholds'")

    weights: dict[str, float] = {}
    for cat in _ALLOWED_CRITICALITIES:
        if cat not in raw_weights:
            raise ValueError(f"Missing criticality weight for '{cat}'")
        val = raw_weights[cat]
        if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(float(val)):
            raise ValueError(f"Non-finite or non-numeric weight for '{cat}'")
        fval = float(val)
        if fval <= 0.0 or fval > 1.0:
            raise ValueError(f"Weight for '{cat}' must be in (0.0, 1.0], got {fval}")
        weights[cat] = fval

    thresholds: dict[str, tuple[float, float]] = {}
    for lvl in _REQUIRED_LEVELS:
        if lvl not in raw_thresholds:
            raise ValueError(f"Missing risk threshold range for '{lvl}'")
        bounds = raw_thresholds[lvl]
        if not isinstance(bounds, (list, tuple)) or len(bounds) != 2:
            raise ValueError(f"Threshold for '{lvl}' must be [low, high]")
        lo, hi = bounds[0], bounds[1]
        if (
            isinstance(lo, bool)
            or isinstance(hi, bool)
            or not isinstance(lo, (int, float))
            or not isinstance(hi, (int, float))
            or not math.isfinite(float(lo))
            or not math.isfinite(float(hi))
        ):
            raise ValueError(f"Threshold bounds for '{lvl}' must be finite numbers")
        flo, fhi = float(lo), float(hi)
        if flo >= fhi:
            raise ValueError(f"Threshold lower bound must be < upper bound for '{lvl}'")
        thresholds[lvl] = (flo, fhi)

    # Verify contiguous coverage from 0.0 to >= 1.0 with no gaps or overlaps
    ordered = [thresholds[lvl] for lvl in _REQUIRED_LEVELS]
    if ordered[0][0] != 0.0:
        raise ValueError(f"Lowest risk threshold must start at 0.0, got {ordered[0][0]}")
    for i in range(1, len(ordered)):
        if not math.isclose(ordered[i][0], ordered[i - 1][1], abs_tol=1e-9):
            raise ValueError(
                f"Risk thresholds must be contiguous without gaps/overlaps: {ordered[i-1]} vs {ordered[i]}"
            )
    if ordered[-1][1] <= 1.0:
        raise ValueError("Highest risk threshold upper bound must be > 1.0 to cover score=1.0")

    return weights, thresholds


class RiskAnalysisAgent:
    """
    Configurable mathematical distance/proximity-based risk-scoring agent.
    """

    BASELINE_CAP = 0.12

    def __init__(
        self,
        guidelines_path: Optional[str | Path] = None,
        risk_models_path: Optional[str | Path] = None,
    ) -> None:
        self.guidelines_path = Path(guidelines_path) if guidelines_path else (_DEFAULT_DATA_DIR / "clinical_guidelines.json")
        self.risk_models_path = Path(risk_models_path) if risk_models_path else (_DEFAULT_DATA_DIR / "risk_models.json")

        self._feature_weights = {
            "proximity": 0.65,
            "criticality": 0.20,
            "patient_baseline": 0.15,
        }
        self._comorbidity_weights: dict[str, float] = {}
        self._organ_defaults: dict[str, Any] = {}

        self.CRITICALITY_WEIGHTS, self.RISK_THRESHOLDS = load_and_validate_risk_model(
            self.risk_models_path
        )
        self._load_guidelines()

    def _load_guidelines(self) -> None:
        """Load clinical guidelines and weights from JSON."""
        if not self.guidelines_path.exists():
            raise ValueError(f"Clinical guidelines file missing: {self.guidelines_path}")
        try:
            data = json.loads(self.guidelines_path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise ValueError(f"Invalid clinical guidelines JSON: {exc}") from exc
        if not isinstance(data, dict):
            raise ValueError("Clinical guidelines must be a JSON object")
        self._comorbidity_weights = data.get("comorbidity_weights", {})
        self._organ_defaults = data.get("organ_defaults", {})
        log.info(f"RiskAnalysisAgent: Loaded guidelines from {self.guidelines_path}")

    @staticmethod
    def _validate_finite_float(val: Any, name: str) -> float:
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            raise ValueError(f"Invalid non-numeric {name}: {val!r}")
        fval = float(val)
        if not math.isfinite(fval):
            raise ValueError(f"Non-finite {name}: {val!r}")
        return fval

    def analyze(self, action: dict, anatomy_model: dict, patient_profile: dict) -> dict:
        """
        Compute deterministic proximity/weighted surgical risk assessment.
        Rejects NaN, Inf, missing coordinates, or invalid anatomical radii.
        """
        if not isinstance(action, dict):
            raise ValueError("action must be a dict")
        if not isinstance(anatomy_model, dict):
            raise ValueError("anatomy_model must be a dict")
        if not isinstance(patient_profile, dict):
            raise ValueError("patient_profile must be a dict")

        for coord in ("x", "y", "z"):
            if coord not in action:
                raise ValueError(f"Missing coordinate '{coord}' in action")
        x = self._validate_finite_float(action["x"], "x")
        y = self._validate_finite_float(action["y"], "y")
        z = self._validate_finite_float(action["z"], "z")

        critical_zones = anatomy_model.get("critical_zones")
        if critical_zones is None:
            critical_zones = []
        if not isinstance(critical_zones, list):
            raise ValueError("anatomy_model.critical_zones must be a list")

        raw_baseline = patient_profile.get("patient_risk_profile", {}).get("baseline_risk", 0.05)
        raw_baseline_f = self._validate_finite_float(raw_baseline, "baseline_risk")
        if raw_baseline_f < 0.0:
            raise ValueError("baseline_risk must be non-negative")
        baseline_contribution = min(raw_baseline_f, self.BASELINE_CAP)

        affected_structures: list[dict[str, Any]] = []
        proximity_scores: list[float] = []

        for zone in critical_zones:
            if not isinstance(zone, dict) or "center" not in zone:
                raise ValueError("Invalid critical zone entry")
            center = zone["center"]
            cx = self._validate_finite_float(center["x"], "zone.center.x")
            cy = self._validate_finite_float(center["y"], "zone.center.y")
            cz = self._validate_finite_float(center["z"], "zone.center.z")
            radius = self._validate_finite_float(
                zone.get("patient_adjusted_radius", zone.get("radius", 0.0)),
                "zone.radius",
            )
            if radius <= 0.0:
                raise ValueError(f"Critical zone '{zone.get('id', 'unknown')}' has non-positive radius: {radius}")

            dist = math.sqrt((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2)
            proximity = dist / radius

            if proximity > 1.5:
                continue

            crit = zone.get("criticality", "moderate")
            weight = self.CRITICALITY_WEIGHTS.get(crit)
            if weight is None:
                raise ValueError(f"Unknown criticality '{crit}' in zone '{zone.get('id', 'unknown')}'")

            prox_feat = math.exp(-0.5 * (proximity ** 2)) if proximity > 0 else 1.0
            crit_feat = weight
            raw_score = (
                prox_feat * self._feature_weights["proximity"]
                + crit_feat * self._feature_weights["criticality"]
                + baseline_contribution * self._feature_weights["patient_baseline"]
            )
            weighted_score = 1.0 / (1.0 + math.exp(-10.0 * (raw_score - 0.5)))
            zone_contribution = min(1.0, weighted_score * weight)

            proximity_scores.append(zone_contribution)
            affected_structures.append({
                "id": zone["id"],
                "name": zone["name"],
                "type": zone["type"],
                "criticality": crit,
                "distance": round(dist, 4),
                "proximity_ratio": round(proximity, 4),
                "risk_contribution": round(zone_contribution, 4),
                "consequence": zone.get("consequence", "Tissue integrity risk"),
                "inside_zone": proximity <= 1.0,
            })

        affected_structures.sort(key=lambda s: s["risk_contribution"], reverse=True)

        if proximity_scores:
            dominant = max(proximity_scores)
            secondary = sum(s for s in proximity_scores if s < dominant) * 0.08
            total_risk = min(1.0, max(0.0, dominant + secondary))
        else:
            total_risk = min(1.0, max(0.0, baseline_contribution))

        bleeding_risk = self._compute_bleeding_risk(affected_structures, total_risk)
        nerve_risk = self._compute_nerve_risk(affected_structures, total_risk)
        complication_risk = self._compute_complication_risk(total_risk, patient_profile)
        risk_level = self._classify_risk(total_risk)

        return {
            "risk_score": round(total_risk, 4),
            "total_risk_raw": total_risk,
            "risk_level": risk_level,
            "affected_structures": affected_structures,
            "component_risks": {
                "bleeding_risk": round(bleeding_risk, 4),
                "nerve_damage_risk": round(nerve_risk, 4),
                "complication_probability": round(complication_risk, 4),
            },
            "structures_violated": sum(1 for s in affected_structures if s["inside_zone"]),
            "agent": "RiskAnalysisAgent",
            "model_version": "1.2.0-math",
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
        base_mult = self._organ_defaults.get(organ, {}).get("base_risk_multiplier", 1.0)
        comorbidities = patient_profile.get("comorbidities", [])
        comorbidity_total = sum(
            self._comorbidity_weights.get(c.lower(), 0.05) for c in comorbidities
        )
        age_factor = rp.get("age_risk", 0.05)
        raw_risk = (risk_score * 0.5 * base_mult) + (comorbidity_total * 0.35) + (age_factor * 0.15)
        return min(1.0, max(0.0, raw_risk))

    def _classify_risk(self, score: float) -> str:
        for level, (low, high) in self.RISK_THRESHOLDS.items():
            if low <= score < high:
                return level
        return "critical"
