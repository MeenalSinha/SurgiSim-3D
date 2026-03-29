"""
Agent Orchestrator
Coordinates all 7 agents in the SurgiSim-3D multi-agent pipeline.

Pipeline: InputAgent -> AnatomyAgent -> [per action:
  SimulationCapture -> RiskAgent -> ComplianceAgent ->
  ExplainabilityAgent -> AuditAgent]

Every stage emits a structured log line with request_id for tracing.
"""
from agents.input_agent import InputAgent
from agents.anatomy_agent import AnatomyAgent
from agents.risk_agent import RiskAnalysisAgent
from agents.compliance_agent import ComplianceGuardrailAgent
from agents.explainability_agent import ExplainabilityAgent
from agents.audit_agent import AuditAgent
from core.state import SimulationState
from core.logging import get_logger

log = get_logger("agents.orchestrator")

try:
    from middleware.request_id import get_request_id
except ImportError:
    def get_request_id() -> str:
        return "—"


class AgentOrchestrator:
    """
    Sequential multi-agent pipeline coordinator.
    All agents are stateless; shared state lives in SimulationState.

    Each surgical action triggers a coordinated multi-agent loop involving
    risk analysis, compliance validation, explanation generation, and audit
    logging. For instance, if an incision intersects a critical artery, the
    compliance agent flags the action as unsafe and prevents progression.
    All agent decisions are logged with timestamps and reasoning, ensuring
    full traceability.
    """

    def __init__(self, state: SimulationState):
        self.state                = state
        self.input_agent          = InputAgent()
        self.anatomy_agent        = AnatomyAgent()
        self.risk_agent           = RiskAnalysisAgent()
        self.compliance_agent     = ComplianceGuardrailAgent()
        self.explainability_agent = ExplainabilityAgent()
        self.audit_agent          = AuditAgent()

    # ── Stage 1 + 2: Setup pipeline ──────────────────────────────────────────

    def run_input_agent(self, raw_data: dict) -> dict:
        result = self.input_agent.process(raw_data)
        self.state.patient_data = result
        self.state.add_audit_entry({
            "agent":        "InputAgent",
            "event":        "patient_data_processed",
            "patient_id":   result["patient_id"],
            "organ":        result["organ"],
            "baseline_risk": result["patient_risk_profile"]["baseline_risk"],
        })
        log.info("InputAgent.processed", extra={
            "patient_id": result["patient_id"],
            "organ":      result["organ"],
            "request_id": get_request_id(),
        })
        return result

    def run_anatomy_agent(self, patient_profile: dict) -> dict:
        result = self.anatomy_agent.generate(patient_profile)
        self.state.anatomy_model = result
        self.state.add_audit_entry({
            "agent":              "AnatomyAgent",
            "event":              "anatomy_model_generated",
            "organ":              result["organ"],
            "critical_zones_count": len(result["critical_zones"]),
        })
        log.info("AnatomyAgent.generated", extra={
            "organ":       result["organ"],
            "zones":       len(result["critical_zones"]),
            "request_id":  get_request_id(),
        })
        return result

    # ── Stage 3–7: Per-action pipeline ───────────────────────────────────────

    def run_full_pipeline(self, action: dict, patient_id: str) -> dict:
        """
        Execute the complete agent pipeline for a single surgical action.
        Auto-initialises demo patient if no patient is loaded.
        """
        if not self.state.anatomy_model:
            demo = {
                "patient_id":    patient_id,
                "age":           54,
                "organ":         "liver",
                "comorbidities": ["hypertension", "mild_anemia"],
                "scan_metadata": {"resolution": "1.5mm", "modality": "CT"},
            }
            self.run_input_agent(demo)
            self.run_anatomy_agent(self.state.patient_data)

        patient_profile = self.state.patient_data
        anatomy_model   = self.state.anatomy_model
        self.state.add_action(action)
        req_id = get_request_id()

        log.info("pipeline.start", extra={
            "action_number": self.state.action_counter,
            "x": action["x"], "y": action["y"], "z": action["z"],
            "request_id": req_id,
        })

        # ── Stage 3: Simulation capture ──────────────────────────────────────
        self.state.add_audit_entry({
            "agent":       "SimulationAgent",
            "event":       "surgical_action_captured",
            "action_type": action.get("type", "incision"),
            "coordinates": {"x": action["x"], "y": action["y"], "z": action["z"]},
        })

        # ── Stage 4: Risk Analysis ────────────────────────────────────────────
        risk_result = self.risk_agent.analyze(action, anatomy_model, patient_profile)

        self.state.add_audit_entry({
            "agent":              "RiskAnalysisAgent",
            "event":              "risk_computed",
            "risk_score":         risk_result["risk_score"],
            "risk_level":         risk_result["risk_level"],
            "affected_structures": len(risk_result["affected_structures"]),
        })

        log.info("RiskAgent.result", extra={
            "risk_score":  risk_result["risk_score"],
            "risk_level":  risk_result["risk_level"],
            "structures":  len(risk_result["affected_structures"]),
            "request_id":  req_id,
        })

        if risk_result["risk_level"] in {"high", "critical"}:
            self.state.high_risk_count += 1

        # ── Stage 5: Compliance ───────────────────────────────────────────────
        compliance_result = self.compliance_agent.evaluate(risk_result)

        if compliance_result["compliance_status"] == "BLOCKED":
            self.state.compliance_violations += 1

        self.state.add_audit_entry({
            "agent":          "ComplianceGuardrailAgent",
            "event":          "compliance_evaluated",
            "status":         compliance_result["compliance_status"],
            "can_proceed":    compliance_result["can_proceed"],
            "rules_triggered": len(compliance_result["triggered_rules"]),
        })

        log.info("ComplianceAgent.result", extra={
            "status":      compliance_result["compliance_status"],
            "can_proceed": compliance_result["can_proceed"],
            "request_id":  req_id,
        })

        # ── Stage 6: Explainability ───────────────────────────────────────────
        explanation = self.explainability_agent.explain(
            action, risk_result, compliance_result, patient_profile
        )

        self.state.add_audit_entry({
            "agent":             "ExplainabilityAgent",
            "event":             "explanation_generated",
            "compliance_status": compliance_result["compliance_status"],
        })

        # ── Stage 7: Audit ────────────────────────────────────────────────────
        audit_entry = self.audit_agent.log_action(
            action=action,
            risk_result=risk_result,
            compliance_result=compliance_result,
            explanation=explanation,
            session_id=self.state.session_id,
            action_number=self.state.action_counter,
        )

        # Store full structured entry for report generation
        self.state.audit_log.append(audit_entry)

        self.state.add_audit_entry({
            "agent":      "AuditAgent",
            "event":      "audit_entry_written",
            "entry_id":   audit_entry["entry_id"],
            "outcome":    audit_entry["outcome"]["result"],
            "request_id": req_id,
        })

        log.info("pipeline.complete", extra={
            "entry_id":    audit_entry["entry_id"],
            "outcome":     audit_entry["outcome"]["result"],
            "request_id":  req_id,
        })

        return {
            "session_id":          self.state.session_id,
            "action_number":       self.state.action_counter,
            "action":              action,
            "risk_score":          risk_result["risk_score"],
            "risk_level":          risk_result["risk_level"],
            "affected_structures": risk_result["affected_structures"],
            "component_risks":     risk_result["component_risks"],
            "compliance_status":   compliance_result["compliance_status"],
            "can_proceed":         compliance_result["can_proceed"],
            "triggered_rules":     compliance_result["triggered_rules"],
            "explanation":         explanation,
            "audit_entry":         audit_entry,
            "visual_feedback":     self._visual_feedback(
                risk_result["risk_level"], compliance_result["compliance_status"]
            ),
        }

    # ── Report ────────────────────────────────────────────────────────────────

    def generate_report(self) -> dict:
        structured = [e for e in self.state.audit_log if "compliance_decision" in e]
        summary = self.audit_agent.generate_session_summary(structured, self.state.session_id)

        return {
            "session_id":           self.state.session_id,
            "patient_id":           self.state.patient_data.get("patient_id", "UNKNOWN"),
            "organ":                self.state.patient_data.get("organ", "unknown"),
            "total_actions":        self.state.action_counter,
            "high_risk_actions":    self.state.high_risk_count,
            "compliance_violations": self.state.compliance_violations,
            "summary":              summary,
            "improvement_suggestions": self._suggestions(),
            "agents_active": [
                "InputAgent", "AnatomyAgent", "SimulationAgent",
                "RiskAnalysisAgent", "ComplianceGuardrailAgent",
                "ExplainabilityAgent", "AuditAgent",
            ],
        }

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _suggestions(self) -> list[str]:
        suggestions = []
        if self.state.compliance_violations > 0:
            suggestions.append(
                f"{self.state.compliance_violations} action(s) blocked. "
                "Review anatomical landmarks and safe corridor guidance before each incision."
            )
        if self.state.high_risk_count > 2:
            suggestions.append(
                "Multiple high-risk actions detected. "
                "Consider additional imaging review or pre-operative simulation training."
            )
        if self.state.action_counter == 0:
            suggestions.append(
                "No simulation actions recorded. Begin by clicking on the 3D organ model."
            )
        if not suggestions:
            suggestions.append(
                "Surgical technique demonstrates appropriate anatomical awareness. "
                "Continue with standard protocol."
            )
        return suggestions

    def _visual_feedback(self, risk_level: str, compliance_status: str) -> dict:
        colors = {
            "safe":     "#16a34a",
            "moderate": "#d97706",
            "high":     "#dc2626",
            "critical": "#7c2d12",
        }
        return {
            "incision_color":  colors.get(risk_level, "#6b7280"),
            "pulse_animation": compliance_status in {"BLOCKED", "FLAGGED"},
            "highlight_zones": compliance_status == "BLOCKED",
            "risk_level":      risk_level,
        }
