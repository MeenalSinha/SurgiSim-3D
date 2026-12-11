import os
import json
import math
from pathlib import Path
import random
from core.logging import get_logger

logger = get_logger("agents.anatomy")
_DEFAULT_LIBRARY_PATH = str(Path(__file__).resolve().parent.parent / "data" / "anatomy_library.json")

class AnatomyAgent:
    """
    Data-driven Anatomy Generation Agent.
    Loads anatomical definitions from external library files.
    """

    def __init__(self, library_path: str = _DEFAULT_LIBRARY_PATH):
        self.library = self._load_library(library_path)

    def _load_library(self, path: str) -> dict:
        try:
            if os.path.exists(path):
                with open(path, "r") as f:
                    return json.load(f)
            logger.warning(f"Library not found at {path}, using empty defaults")
            return {}
        except Exception as e:
            logger.error(f"Failed to load anatomy library: {e}")
            return {}

    def generate(self, patient_profile: dict) -> dict:
        """
        Generate anatomical model from patient profile.
        Returns 3D model data with critical zone coordinates.
        """
        organ = patient_profile.get("organ", "liver")
        organ_config = patient_profile.get("organ_config", {})
        dims = organ_config.get("dimensions", {"width": 2.8, "height": 1.6, "depth": 2.2})
        baseline_risk = patient_profile.get("patient_risk_profile", {}).get("baseline_risk", 0.1)

        organ_data = self.library.get(organ, self.library.get("liver", {}))
        
        # Determine if we're using the new structure or the old one (for backward compatibility)
        if isinstance(organ_data, list):
            critical_zones_raw = organ_data
            corridors = []
            layers = ["surface", "parenchyma", "core"]
        else:
            critical_zones_raw = organ_data.get("zones", [])
            corridors = organ_data.get("corridors", [])
            layers = organ_data.get("layers", ["surface", "parenchyma", "core"])

        # Apply patient-specific risk modifiers to zones
        adjusted_zones = []
        for zone in critical_zones_raw:
            z = zone.copy()
            # If the zone has its own radius, adjust it. If not, don't crash.
            radius = z.get("radius", 0.2)
            z["patient_adjusted_radius"] = round(
                radius * (1 + baseline_risk * 0.5), 3
            )
            adjusted_zones.append(z)

        anatomy_model = {
            "organ": organ,
            "model_type": "synthetic_3d",
            "dimensions": dims,
            "critical_zones": adjusted_zones,
            "safe_corridors": corridors,
            "tissue_layers": layers,
            "surface_mesh": {
                "vertices": 2048,
                "faces": 4096,
                "resolution": "medium",
            },
            "color_map": {
                "parenchyma": "#e8c5a0",
                "vessels": "#c0392b",
                "nerves": "#f39c12",
                "safe_zone": "#27ae60",
            },
            "agent": "AnatomyAgent",
            "status": "generated",
        }

        return anatomy_model
