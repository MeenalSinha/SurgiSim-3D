"""
Agent Orchestrator
Coordinates all 7 agents in the SurgiSim-RT analytical pipeline and optionally
reconciles with the independent QNX Safety Supervisor via DecisionArbitrator.

Pipeline: InputAgent -> AnatomyAgent -> [per action:
  SimulationAgent -> RiskAnalysisAgent -> ComplianceGuardrailAgent ->
  ExplainabilityAgent -> AuditAgent -> (QnxBridgeClient + DecisionArbitrator)]
"""
from __future__ import annotations

import copy
from datetime import datetime, timezone
import hashlib
from typing import Any, Awaitable, Callable, Optional
import uuid

from agents.anatomy_agent import AnatomyAgent
from agents.audit_agent import AuditAgent
from agents.compliance_agent import ComplianceGuardrailAgent
from agents.explainability_agent import ExplainabilityAgent
from agents.input_agent import InputAgent
from agents.risk_agent import RiskAnalysisAgent
from agents.simulation_agent import SimulationAgent
from core.arbitrator import DecisionArbitrator, FinalArbitrationResult
from core.config import Settings
from core.contracts import ActionInputContract
from core.logging import get_logger
from core.state import SimulationState
from qnx_bridge.client import QnxBridgeClient
from qnx_bridge.models import ActionProposal, Position3D

log = get_logger("agents.orchestrator")

try:
    from middleware.request_id import get_request_id
except ImportError:
    def get_request_id() -> str:
        return "—"


class AgentOrchestrator:
    """
    Sequential 7-agent analytical coordinator with optional QNX arbitration.
    """

    def __init__(
        self,
        state: SimulationState,
        settings: Optional[Settings] = None,
        qnx_bridge: Optional[QnxBridgeClient] = None,
        arbitrator: Optional[DecisionArbitrator] = None,
        require_qnx: bool = False,
        persist_audit_fn: Optional[Callable[[dict[str, Any]], Awaitable[None]]] = None,
    ) -> None:
        self.state = state
        self.settings = settings
        self.qnx_bridge = qnx_bridge
        self.arbitrator = arbitrator or DecisionArbitrator()
        self.require_qnx = require_qnx
        self._persist_audit_fn = persist_audit_fn

        if settings is not None:
            self.input_agent = InputAgent(guidelines_path=str(settings.clinical_guidelines_path))
            self.anatomy_agent = AnatomyAgent(library_path=str(settings.anatomy_library_path))
            self.simulation_agent = SimulationAgent()
            self.risk_agent = RiskAnalysisAgent(
                guidelines_path=settings.clinical_guidelines_path,
                risk_models_path=settings.risk_models_path,
            )
            self.compliance_agent = ComplianceGuardrailAgent(
                rules_path=settings.compliance_rules_path
            )
            self.explainability_agent = ExplainabilityAgent(
                templates_path=settings.explainability_templates_path
            )
        else:
            self.input_agent = InputAgent()
            self.anatomy_agent = AnatomyAgent()
            self.simulation_agent = SimulationAgent()
            self.risk_agent = RiskAnalysisAgent()
            self.compliance_agent = ComplianceGuardrailAgent()
            self.explainability_agent = ExplainabilityAgent()
        self.audit_agent = AuditAgent()

    # ── Stage 1 + 2: Setup pipeline ──────────────────────────────────────────

    async def run_input_agent(self, raw_data: dict) -> dict:
        result = self.input_agent.process(copy.deepcopy(raw_data))
        self.state.patient_data = result
        self.state.add_audit_entry({
            "agent": "InputAgent",
            "event": "patient_data_processed",
            "patient_id": result["patient_id"],
            "organ": result["organ"],
            "baseline_risk": result["patient_risk_profile"]["baseline_risk"],
        })
        log.info(
            "InputAgent.processed",
            extra={
                "patient_id": result["patient_id"],
                "organ": result["organ"],
                "request_id": get_request_id(),
            },
        )
        return result

    async def run_anatomy_agent(self, patient_profile: dict) -> dict:
        result = self.anatomy_agent.generate(copy.deepcopy(patient_profile))
        self.state.anatomy_model = result
        self.state.add_audit_entry({
            "agent": "AnatomyAgent",
            "event": "anatomy_model_generated",
            "organ": result["organ"],
            "critical_zones_count": len(result["critical_zones"]),
        })
        log.info(
            "AnatomyAgent.generated",
            extra={
                "organ": result["organ"],
                "zones": len(result["critical_zones"]),
                "request_id": get_request_id(),
            },
        )
        return result

    # ── Stage 3–7 (+ QNX Arbitration): Per-action pipeline ───────────────────

    async def run_full_pipeline(self, action: dict, patient_id: str) -> dict[str, Any]:
        """
        Execute the sequential 7-agent analytical pipeline and reconcile with QNX when configured.
        """
        validated_action = ActionInputContract.model_validate(action)
        action_copy = validated_action.model_dump()

        if not self.state.anatomy_model:
            demo = {
                "patient_id": patient_id,
                "age": 54,
                "organ": "liver",
                "comorbidities": ["hypertension", "mild_anemia"],
                "scan_metadata": {"resolution": "1.5mm", "modality": "CT"},
            }
            await self.run_input_agent(demo)
            await self.run_anatomy_agent(self.state.patient_data)

        patient_profile = self.state.patient_data
        anatomy_model = self.state.anatomy_model
        self.state.add_action(action_copy)

        req_id = get_request_id()
        if not req_id or req_id == "—":
            req_id = f"REQ-{uuid.uuid4().hex[:12].upper()}"
        action_num = self.state.action_counter
        candidate_id = f"{self.state.session_id}-ACT-{action_num:04d}"
        if len(candidate_id) <= 64:
            action_id = candidate_id
        else:
            sid_hash = hashlib.sha256(self.state.session_id.encode("utf-8")).hexdigest()[:16]
            action_id = f"{sid_hash}-ACT-{action_num:04d}"

        # Stage 3: Simulation capture
        sim_capture = self.simulation_agent.capture(action_copy)
        self.state.add_audit_entry(sim_capture)

        # Stage 4: Risk Analysis
        risk_result = self.risk_agent.analyze(action_copy, anatomy_model, patient_profile)
        if risk_result["risk_level"] in {"high", "critical"}:
            self.state.high_risk_count += 1

        # Stage 5: Analytical Compliance
        compliance_result = self.compliance_agent.evaluate(risk_result)

        # Optional / Required QNX Supervision & Arbitration (Phase 9)
        arbitration: Optional[FinalArbitrationResult] = None
        final_decision = compliance_result["compliance_status"]
        final_can_proceed = compliance_result["can_proceed"]

        if self.qnx_bridge is not None or self.require_qnx:
            qnx_decision = None
            qnx_error: Optional[Exception] = None
            if self.qnx_bridge is None:
                qnx_error = RuntimeError("QnxBridgeClient is required but not initialized")
            else:
                proposal = ActionProposal(
                    request_id=req_id,
                    sequence_num=action_num,
                    session_id=self.state.session_id,
                    action_id=action_id,
                    organ=patient_profile.get("organ", "liver"),
                    action_type=action_copy.get("type", "incision"),
                    position=Position3D(
                        x=action_copy["x"],
                        y=action_copy["y"],
                        z=action_copy["z"],
                    ),
                    policy_version=(
                        self.settings.qnx_expected_policy_version
                        if self.settings is not None
                        else "1.0.0"
                    ),
                    patient_baseline_risk=float(
                        patient_profile.get("patient_risk_profile", {}).get("baseline_risk", 0.05)
                    ),
                    request_timestamp_utc=datetime.now(timezone.utc).isoformat(),
                )
                try:
                    qnx_decision = await self.qnx_bridge.send_action_proposal(proposal)
                except Exception as exc:
                    qnx_error = exc

            arbitration = self.arbitrator.arbitrate(
                correlation_id=req_id,
                session_id=self.state.session_id,
                action_id=action_id,
                analytical_compliance=compliance_result,
                qnx_decision=qnx_decision,
                qnx_error=qnx_error,
            )
            final_decision = arbitration.final_decision
            final_can_proceed = arbitration.can_proceed

        if not final_can_proceed or final_decision in {"BLOCKED", "FAIL_CLOSED"}:
            self.state.compliance_violations += 1

        # Stage 6: Explainability (using reconciled status when arbitrated)
        reconciled_compliance = {
            **compliance_result,
            "compliance_status": final_decision if arbitration is not None else compliance_result["compliance_status"],
            "can_proceed": final_can_proceed,
        }
        explanation = self.explainability_agent.explain(
            action_copy, risk_result, reconciled_compliance, patient_profile
        )

        # Stage 7: Audit
        audit_entry = self.audit_agent.log_action(
            action=action_copy,
            risk_result=risk_result,
            compliance_result=reconciled_compliance,
            explanation=explanation,
            session_id=self.state.session_id,
            action_number=action_num,
        )
        audit_entry["correlation_id"] = req_id
        audit_entry["action_id"] = action_id
        if arbitration is not None:
            audit_entry["arbitration"] = arbitration.model_dump()

        self.state.audit_log.append(audit_entry)

        if self._persist_audit_fn is not None:
            await self._persist_audit_fn(audit_entry)

        response: dict[str, Any] = {
            "session_id": self.state.session_id,
            "correlation_id": req_id,
            "action_id": action_id,
            "action_number": action_num,
            "action": action_copy,
            "risk_score": risk_result["risk_score"],
            "risk_level": risk_result["risk_level"],
            "affected_structures": risk_result["affected_structures"],
            "component_risks": risk_result["component_risks"],
            "analytical_status": compliance_result["compliance_status"],
            "compliance_status": final_decision,
            "can_proceed": final_can_proceed,
            "triggered_rules": compliance_result["triggered_rules"],
            "explanation": explanation,
            "audit_entry": audit_entry,
            "visual_feedback": self._visual_feedback(
                risk_result["risk_level"], final_decision
            ),
        }
        if arbitration is not None:
            response["arbitration"] = arbitration.model_dump()
        return response

    # ── Report ────────────────────────────────────────────────────────────────

    def generate_report(self) -> dict[str, Any]:
        structured = [e for e in self.state.audit_log if "compliance_decision" in e]
        summary = self.audit_agent.generate_session_summary(structured, self.state.session_id)

        return {
            "session_id": self.state.session_id,
            "patient_id": self.state.patient_data.get("patient_id", "UNKNOWN"),
            "organ": self.state.patient_data.get("organ", "unknown"),
            "total_actions": self.state.action_counter,
            "high_risk_actions": self.state.high_risk_count,
            "compliance_violations": self.state.compliance_violations,
            "summary": summary,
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

    def _visual_feedback(self, risk_level: str, compliance_status: str) -> dict[str, Any]:
        colors = {
            "safe": "#16a34a",
            "moderate": "#d97706",
            "high": "#dc2626",
            "critical": "#7c2d12",
        }
        return {
            "incision_color": colors.get(risk_level, "#6b7280"),
            "pulse_animation": compliance_status in {"BLOCKED", "FLAGGED", "FAIL_CLOSED"},
            "highlight_zones": compliance_status in {"BLOCKED", "FAIL_CLOSED"},
            "risk_level": risk_level,
        }
