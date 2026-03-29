"""
Agent 2: Anatomy Generation Agent
Generates a 3D anatomical model with critical zones (arteries, nerves).
"""
import math
import random


class AnatomyAgent:
    """
    Generates synthetic anatomical model data including:
    - Critical zone definitions (arteries, nerves, veins)
    - Safe zone corridors
    - Tissue density maps
    """

    CRITICAL_ZONE_TEMPLATES = {
        "liver": [
            {
                "id": "portal_vein",
                "name": "Portal Vein",
                "type": "major_vessel",
                "center": {"x": 0.1, "y": 0.2, "z": 0.0},
                "radius": 0.22,
                "criticality": "critical",
                "consequence": "Massive hemorrhage - life threatening",
            },
            {
                "id": "hepatic_artery",
                "name": "Hepatic Artery",
                "type": "artery",
                "center": {"x": -0.15, "y": 0.25, "z": 0.05},
                "radius": 0.18,
                "criticality": "critical",
                "consequence": "Arterial bleeding - immediate intervention required",
            },
            {
                "id": "bile_duct",
                "name": "Common Bile Duct",
                "type": "duct",
                "center": {"x": 0.2, "y": 0.1, "z": -0.1},
                "radius": 0.15,
                "criticality": "high",
                "consequence": "Biliary leak - complex repair needed",
            },
            {
                "id": "ivc",
                "name": "Inferior Vena Cava",
                "type": "major_vessel",
                "center": {"x": 0.55, "y": 0.0, "z": 0.0},
                "radius": 0.2,
                "criticality": "critical",
                "consequence": "Catastrophic venous bleeding",
            },
            {
                "id": "hepatic_vein_right",
                "name": "Right Hepatic Vein",
                "type": "vein",
                "center": {"x": 0.35, "y": 0.3, "z": 0.1},
                "radius": 0.14,
                "criticality": "high",
                "consequence": "Significant blood loss",
            },
        ],
        "brain": [
            {
                "id": "motor_cortex",
                "name": "Motor Cortex",
                "type": "nerve_region",
                "center": {"x": 0.0, "y": 0.5, "z": 0.2},
                "radius": 0.25,
                "criticality": "critical",
                "consequence": "Permanent motor deficit - paralysis risk",
            },
            {
                "id": "broca_area",
                "name": "Broca's Area",
                "type": "nerve_region",
                "center": {"x": -0.4, "y": 0.2, "z": 0.0},
                "radius": 0.2,
                "criticality": "critical",
                "consequence": "Permanent speech impairment",
            },
            {
                "id": "middle_cerebral_artery",
                "name": "Middle Cerebral Artery",
                "type": "artery",
                "center": {"x": 0.3, "y": 0.0, "z": 0.0},
                "radius": 0.15,
                "criticality": "critical",
                "consequence": "Stroke - large territory infarction",
            },
            {
                "id": "optic_tract",
                "name": "Optic Tract",
                "type": "nerve",
                "center": {"x": 0.1, "y": -0.1, "z": -0.3},
                "radius": 0.12,
                "criticality": "high",
                "consequence": "Visual field loss",
            },
        ],
        "kidney": [
            {
                "id": "renal_artery",
                "name": "Renal Artery",
                "type": "artery",
                "center": {"x": 0.0, "y": 0.0, "z": 0.3},
                "radius": 0.18,
                "criticality": "critical",
                "consequence": "Renal ischemia - organ loss",
            },
            {
                "id": "ureter",
                "name": "Ureter",
                "type": "duct",
                "center": {"x": -0.2, "y": -0.5, "z": 0.0},
                "radius": 0.12,
                "criticality": "high",
                "consequence": "Urinary obstruction or leak",
            },
            {
                "id": "collecting_system",
                "name": "Collecting System",
                "type": "duct",
                "center": {"x": 0.0, "y": 0.1, "z": 0.0},
                "radius": 0.2,
                "criticality": "moderate",
                "consequence": "Urine leak requiring drainage",
            },
        ],
    }

    def generate(self, patient_profile: dict) -> dict:
        """
        Generate anatomical model from patient profile.
        Returns 3D model data with critical zone coordinates.
        """
        organ = patient_profile.get("organ", "liver")
        organ_config = patient_profile.get("organ_config", {})
        dims = organ_config.get("dimensions", {"width": 2.8, "height": 1.6, "depth": 2.2})
        baseline_risk = patient_profile.get("patient_risk_profile", {}).get("baseline_risk", 0.1)

        critical_zones = self.CRITICAL_ZONE_TEMPLATES.get(
            organ, self.CRITICAL_ZONE_TEMPLATES["liver"]
        )

        # Apply patient-specific risk modifiers to zones
        adjusted_zones = []
        for zone in critical_zones:
            z = zone.copy()
            z["patient_adjusted_radius"] = round(
                zone["radius"] * (1 + baseline_risk * 0.5), 3
            )
            adjusted_zones.append(z)

        # Generate safe corridor
        safe_corridors = self._compute_safe_corridors(organ, adjusted_zones)

        anatomy_model = {
            "organ": organ,
            "model_type": "synthetic_3d",
            "dimensions": dims,
            "critical_zones": adjusted_zones,
            "safe_corridors": safe_corridors,
            "tissue_layers": self._get_tissue_layers(organ),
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

    def _compute_safe_corridors(self, organ: str, zones: list) -> list:
        """Compute safe surgical approach corridors."""
        if organ == "liver":
            return [
                {"id": "sc_1", "approach": "anterior_left", "clearance": 0.4, "recommended": True},
                {"id": "sc_2", "approach": "lateral_right", "clearance": 0.3, "recommended": False},
                {"id": "sc_3", "approach": "posterior_inferior", "clearance": 0.25, "recommended": False},
            ]
        elif organ == "brain":
            return [
                {"id": "sc_1", "approach": "transcortical_frontal", "clearance": 0.3, "recommended": True},
                {"id": "sc_2", "approach": "interhemispheric", "clearance": 0.2, "recommended": False},
            ]
        else:
            return [
                {"id": "sc_1", "approach": "retroperitoneal", "clearance": 0.35, "recommended": True},
            ]

    def _get_tissue_layers(self, organ: str) -> list:
        layers = {
            "liver": ["capsule", "parenchyma", "periportal", "central_zone"],
            "brain": ["dura", "arachnoid", "cortex", "white_matter", "deep_nuclei"],
            "kidney": ["capsule", "cortex", "medulla", "pelvis"],
        }
        return layers.get(organ, ["surface", "parenchyma", "core"])
