"""Phase 10 Tests: Centralized Settings, Risk Model Validation, Fail-Closed Compliance, Explanation Schema."""
from __future__ import annotations

import asyncio
import copy
import json
import pytest

from agents.compliance_agent import ComplianceGuardrailAgent
from agents.explainability_agent import ExplainabilityAgent
from agents.orchestrator import AgentOrchestrator
from agents.risk_agent import RiskAnalysisAgent, load_and_validate_risk_model
from core.config import Settings
from core.contracts import ExplanationContract
from core.state import SimulationState


class TestCentralizedSettings:
    def test_default_dev_settings_valid(self):
        s = Settings()
        assert s.app_env == "development"
        assert s.risk_models_path.exists()
        assert s.compliance_rules_path.exists()

    def test_production_requires_secrets(self, monkeypatch):
        monkeypatch.setenv("APP_ENV", "production")
        monkeypatch.delenv("JWT_SECRET", raising=False)
        monkeypatch.delenv("QNX_IPC_HMAC_KEY", raising=False)
        monkeypatch.delenv("QNX_EXPECTED_POLICY_SHA256", raising=False)
        with pytest.raises(ValueError):
            Settings()

        # Even with JWT & HMAC secrets, production with qnx_bridge_enabled requires 64-char policy SHA-256
        monkeypatch.setenv("JWT_SECRET", "a" * 32)
        monkeypatch.setenv("QNX_IPC_HMAC_KEY", "b" * 32)
        with pytest.raises(ValueError):
            Settings()

    def test_invalid_database_url_rejected(self):
        with pytest.raises(ValueError):
            Settings(database_url="mysql://bad/db")

    def test_missing_data_file_rejected(self, tmp_path):
        with pytest.raises(ValueError):
            Settings(risk_models_path=tmp_path / "missing.json")


class TestRiskModelAndAgent:
    def test_invalid_risk_model_configs_rejected(self, tmp_path):
        # Missing file
        with pytest.raises(ValueError):
            load_and_validate_risk_model(tmp_path / "none.json")

        # Gap in thresholds
        bad = tmp_path / "gap.json"
        bad.write_text(
            json.dumps({
                "criticality_weights": {"critical": 1.0, "high": 0.7, "moderate": 0.4, "low": 0.15},
                "risk_thresholds": {
                    "safe": [0.0, 0.2],
                    "moderate": [0.25, 0.5],  # gap 0.2..0.25
                    "high": [0.5, 0.75],
                    "critical": [0.75, 1.01],
                },
            }),
            encoding="utf-8",
        )
        with pytest.raises(ValueError):
            load_and_validate_risk_model(bad)

    def test_risk_agent_rejects_nan_inf_and_invalid_radius(self):
        ra = RiskAnalysisAgent()
        anatomy = {"critical_zones": [{"id": "z1", "name": "Z", "type": "artery", "criticality": "critical", "center": {"x": 0.0, "y": 0.0, "z": 0.0}, "radius": 1.0}]}
        profile = {"organ": "liver", "patient_risk_profile": {"baseline_risk": 0.1}}
        with pytest.raises(ValueError):
            ra.analyze({"x": float("nan"), "y": 0.0, "z": 0.0}, anatomy, profile)
        with pytest.raises(ValueError):
            ra.analyze({"x": float("-inf"), "y": 0.0, "z": 0.0}, anatomy, profile)
        bad_anatomy = {"critical_zones": [{"id": "z1", "name": "Z", "type": "artery", "criticality": "critical", "center": {"x": 0.0, "y": 0.0, "z": 0.0}, "radius": 0.0}]}
        with pytest.raises(ValueError):
            ra.analyze({"x": 0.0, "y": 0.0, "z": 0.0}, bad_anatomy, profile)


class TestComplianceFailClosed:
    def test_missing_empty_or_malformed_rules_rejected(self, tmp_path):
        with pytest.raises(ValueError):
            ComplianceGuardrailAgent(rules_path=tmp_path / "missing.json")

        empty = tmp_path / "empty.json"
        empty.write_text("[]", encoding="utf-8")
        with pytest.raises(ValueError):
            ComplianceGuardrailAgent(rules_path=empty)

        bad_status = tmp_path / "bad_status.json"
        bad_status.write_text(
            json.dumps([{
                "rule_id": "R1",
                "name": "Bad",
                "method_name": "_r001",
                "status": "MAGIC",
                "severity": "HIGH",
                "message": "m",
                "guideline": "g",
            }]),
            encoding="utf-8",
        )
        with pytest.raises(ValueError):
            ComplianceGuardrailAgent(rules_path=bad_status)

    def test_empty_rules_or_exception_during_evaluate_fails_closed(self):
        ca = ComplianceGuardrailAgent()
        ca._rules = []  # simulate runtime corruption
        res = ca.evaluate({"risk_score": 0.0, "affected_structures": []})
        assert res["compliance_status"] == "BLOCKED"
        assert res["can_proceed"] is False
        assert res["primary_rule"]["rule_id"] == "CR-FAIL-CLOSED"


class TestExplainabilityAndOrchestrator:
    def test_explanation_matches_frontend_and_contract(self):
        ea = ExplainabilityAgent()
        expl = ea.explain(
            action={"x": 0.1, "y": 0.2, "z": 0.0, "type": "incision"},
            risk_result={
                "risk_score": 0.92,
                "risk_level": "critical",
                "structures_violated": 1,
                "affected_structures": [{
                    "name": "Portal Vein",
                    "type": "vein",
                    "criticality": "critical",
                    "distance": 0.22,
                    "risk_contribution": 0.9,
                    "consequence": "Severe hemorrhage",
                    "inside_zone": True,
                }],
                "component_risks": {"bleeding_risk": 0.95, "nerve_damage_risk": 0.1, "complication_probability": 0.8},
            },
            compliance_result={
                "compliance_status": "BLOCKED",
                "can_proceed": False,
                "triggered_rules": [{"rule_id": "CR-001", "rule_name": "Critical", "status": "BLOCKED"}],
                "primary_rule": {"rule_id": "CR-001"},
            },
            patient_profile={"organ": "liver", "age": 54, "comorbidities": ["hypertension"]},
        )
        validated = ExplanationContract.model_validate(expl)
        assert validated.action_summary.startswith("INCISION")
        assert validated.reasoning_chain[0].step == 1
        assert validated.structure_analysis[0].why_dangerous == "Severe hemorrhage"
        assert validated.structure_analysis[0].distance == "0.22 units"
        assert validated.structure_analysis[0].severity == "critical"

    def test_orchestrator_does_not_mutate_action_and_requires_qnx_when_flagged(self):
        st = SimulationState()
        orc = AgentOrchestrator(st, require_qnx=True, qnx_bridge=None)
        raw_action = {"x": -5.0, "y": -5.0, "z": -5.0, "type": "incision"}
        snapshot = copy.deepcopy(raw_action)
        res = asyncio.run(orc.run_full_pipeline(raw_action, "P-1"))
        assert raw_action == snapshot
        assert res["compliance_status"] == "FAIL_CLOSED"
        assert res["can_proceed"] is False
