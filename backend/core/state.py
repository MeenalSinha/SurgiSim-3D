import uuid
from datetime import datetime
from typing import Any


class SimulationState:
    def __init__(self):
        self.reset()

    def reset(self):
        self.session_id = str(uuid.uuid4())[:8].upper()
        self.audit_log: list[dict] = []
        self.actions: list[dict] = []
        self.patient_data: dict = {}
        self.anatomy_model: dict = {}
        self.action_counter: int = 0
        self.high_risk_count: int = 0
        self.compliance_violations: int = 0

    def add_audit_entry(self, entry: dict):
        self.audit_log.append({
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "step": len(self.audit_log) + 1,
            **entry
        })

    def add_action(self, action: dict):
        self.action_counter += 1
        action["action_number"] = self.action_counter
        self.actions.append(action)
