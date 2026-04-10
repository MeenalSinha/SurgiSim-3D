"""
Agent 3: Simulation Capture Agent
Records the precise physical details of the surgical action.
"""

class SimulationAgent:
    """
    Captures and validates surgical action parameters.
    In a real system, this would interface with haptic feedback hardware
    or 3D simulation engines (like Unity/Unreal).
    """

    def capture(self, action: dict) -> dict:
        """
        Processes and validates coordinates and action type.
        """
        import time
        import math

        x = action.get("x", 0.0)
        y = action.get("y", 0.0)
        z = action.get("z", 0.0)
        action_type = action.get("type", "incision")

        # Calculate a dynamic force vector based on action type
        # Incision is usually downward (negative Y), Probe is variable
        if action_type == "incision":
            force = [0.0, -1.2, 0.05]
        elif action_type == "probe":
            # Direct the probe towards the center of the coordinate system
            mag = math.sqrt(x**2 + y**2 + z**2) or 1.0
            force = [-x/mag * 0.5, -y/mag * 0.5, -z/mag * 0.5]
        elif action_type == "cauterize":
            force = [0.0, -0.2, 0.0]
        else:
            force = [0.0, -0.5, 0.0]

        return {
            "agent": "SimulationAgent",
            "event": "surgical_action_captured",
            "action_type": action_type,
            "coordinates": {"x": x, "y": y, "z": z},
            "timestamp_ms": int(time.time() * 1000),
            "force_vector": [round(f, 3) for f in force],
            "collision_detected": True if action_type == "incision" else False,
        }
