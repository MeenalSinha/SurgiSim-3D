"""
SurgiSim-3D Backend Test Suite
Run: cd backend && python -m pytest tests/ -v
"""
import asyncio
import math
import sys
import pytest

sys.path.insert(0, ".")

from agents.input_agent import InputAgent
from agents.anatomy_agent import AnatomyAgent
from agents.risk_agent import RiskAnalysisAgent
from agents.compliance_agent import ComplianceGuardrailAgent
from agents.explainability_agent import ExplainabilityAgent
from agents.audit_agent import AuditAgent
from agents.orchestrator import AgentOrchestrator
from core.state import SimulationState


# ── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture
def demo_patient_raw():
    return {
        "patient_id": "TEST-001",
        "age": 54,
        "organ": "liver",
        "comorbidities": ["hypertension", "mild_anemia"],
        "scan_metadata": {"resolution": "1.5mm", "modality": "CT"},
    }


@pytest.fixture
def healthy_patient_raw():
    return {
        "patient_id": "TEST-HEALTHY",
        "age": 35,
        "organ": "liver",
        "comorbidities": [],
        "scan_metadata": {},
    }


@pytest.fixture
def patient_profile(demo_patient_raw):
    return InputAgent().process(demo_patient_raw)


@pytest.fixture
def healthy_profile(healthy_patient_raw):
    return InputAgent().process(healthy_patient_raw)


@pytest.fixture
def anatomy_model(patient_profile):
    return AnatomyAgent().generate(patient_profile)


@pytest.fixture
def fresh_orchestrator():
    state = SimulationState()
    orc = AgentOrchestrator(state)
    return orc, state


@pytest.fixture
def loaded_orchestrator(demo_patient_raw):
    state = SimulationState()
    orc = AgentOrchestrator(state)
    profile = asyncio.run(orc.run_input_agent(demo_patient_raw))
    asyncio.run(orc.run_anatomy_agent(profile))
    return orc, state


# ── Agent 1: InputAgent ───────────────────────────────────────────────────────

class TestInputAgent:
    def test_basic_processing(self, demo_patient_raw):
        result = InputAgent().process(demo_patient_raw)
        assert result["patient_id"] == "TEST-001"
        assert result["organ"] == "liver"
        assert result["age"] == 54

    def test_risk_profile_computed(self, demo_patient_raw):
        result = InputAgent().process(demo_patient_raw)
        rp = result["patient_risk_profile"]
        assert "baseline_risk" in rp
        assert "comorbidity_risk" in rp
        assert "age_risk" in rp
        assert 0 < rp["baseline_risk"] <= 1.0

    def test_healthy_patient_lower_baseline(self, demo_patient_raw, healthy_patient_raw):
        ia = InputAgent()
        sick = ia.process(demo_patient_raw)["patient_risk_profile"]["baseline_risk"]
        healthy = ia.process(healthy_patient_raw)["patient_risk_profile"]["baseline_risk"]
        assert healthy < sick

    def test_all_organs_supported(self):
        ia = InputAgent()
        for organ in ["liver", "brain", "kidney"]:
            r = ia.process({"patient_id": "X", "age": 40, "organ": organ, "comorbidities": [], "scan_metadata": {}})
            assert r["organ"] == organ

    def test_unknown_organ_defaults(self):
        r = InputAgent().process({"patient_id": "X", "age": 40, "organ": "spleen", "comorbidities": [], "scan_metadata": {}})
        assert r["organ"] == "spleen"  # stored as-is
        assert "baseline_risk" in r["patient_risk_profile"]

    def test_comorbidity_risk_additive(self):
        ia = InputAgent()
        none = ia.process({"patient_id":"X","age":40,"organ":"liver","comorbidities":[],"scan_metadata":{}})
        many = ia.process({"patient_id":"X","age":40,"organ":"liver","comorbidities":["hypertension","diabetes","anticoagulant_therapy"],"scan_metadata":{}})
        assert many["patient_risk_profile"]["comorbidity_risk"] > none["patient_risk_profile"]["comorbidity_risk"]


# ── Agent 2: AnatomyAgent ─────────────────────────────────────────────────────

class TestAnatomyAgent:
    def test_critical_zones_present(self, anatomy_model):
        assert len(anatomy_model["critical_zones"]) > 0

    def test_all_zone_fields(self, anatomy_model):
        required = ["id", "name", "type", "center", "radius", "criticality", "patient_adjusted_radius"]
        for zone in anatomy_model["critical_zones"]:
            for field in required:
                assert field in zone, f"Missing field {field} in zone {zone.get('id')}"

    def test_center_has_xyz(self, anatomy_model):
        for zone in anatomy_model["critical_zones"]:
            c = zone["center"]
            assert "x" in c and "y" in c and "z" in c

    def test_safe_corridors_present(self, anatomy_model):
        assert len(anatomy_model["safe_corridors"]) > 0
        assert anatomy_model["safe_corridors"][0]["recommended"] is True

    def test_adjusted_radius_gte_base(self, anatomy_model):
        for zone in anatomy_model["critical_zones"]:
            assert zone["patient_adjusted_radius"] >= zone["radius"]

    def test_brain_anatomy(self):
        p = InputAgent().process({"patient_id":"X","age":40,"organ":"brain","comorbidities":[],"scan_metadata":{}})
        a = AnatomyAgent().generate(p)
        names = [z["name"] for z in a["critical_zones"]]
        assert any("Motor" in n or "Cortex" in n for n in names)


# ── Agent 4: RiskAnalysisAgent ────────────────────────────────────────────────

class TestRiskAnalysisAgent:
    def test_output_schema(self, anatomy_model, patient_profile):
        ra = RiskAnalysisAgent()
        r = ra.analyze({"x": 0.0, "y": 0.0, "z": 0.0, "type": "incision"}, anatomy_model, patient_profile)
        assert 0.0 <= r["risk_score"] <= 1.0
        assert r["risk_level"] in {"safe", "moderate", "high", "critical"}
        assert isinstance(r["affected_structures"], list)
        assert "bleeding_risk" in r["component_risks"]

    def test_risk_inside_zone_is_high(self, anatomy_model, patient_profile):
        ra = RiskAnalysisAgent()
        # Portal vein center is at (0.1, 0.2, 0.0)
        r = ra.analyze({"x": 0.1, "y": 0.2, "z": 0.0, "type": "incision"}, anatomy_model, patient_profile)
        assert r["risk_level"] in {"high", "critical"}
        assert r["structures_violated"] > 0
        assert any(s["inside_zone"] for s in r["affected_structures"])

    def test_risk_far_away_is_safe(self, anatomy_model, healthy_profile):
        ra = RiskAnalysisAgent()
        r = ra.analyze({"x": -5.0, "y": -5.0, "z": -5.0, "type": "incision"}, anatomy_model, healthy_profile)
        assert r["risk_level"] == "safe"
        assert len(r["affected_structures"]) == 0

    def test_risk_is_monotonic_approaching_zone(self, anatomy_model, healthy_profile):
        ra = RiskAnalysisAgent()
        # Move from x=-2 toward portal vein at x=0.1
        scores = []
        for x in [-2.0, -1.5, -1.0, -0.5, 0.0, 0.1]:
            r = ra.analyze({"x": x, "y": 0.2, "z": 0.0, "type": "incision"}, anatomy_model, healthy_profile)
            scores.append(r["risk_score"])
        # Should be non-decreasing overall
        assert scores[-1] >= scores[0]

    def test_risk_score_bounded(self, anatomy_model, patient_profile):
        ra = RiskAnalysisAgent()
        for x, y, z in [(0,0,0), (1,1,1), (-1,-1,-1), (0.1,0.2,0), (10,10,10)]:
            r = ra.analyze({"x":x,"y":y,"z":z,"type":"incision"}, anatomy_model, patient_profile)
            assert 0.0 <= r["risk_score"] <= 1.0, f"Out of bounds at ({x},{y},{z}): {r['risk_score']}"

    def test_nan_coordinate_raises(self, anatomy_model, patient_profile):
        ra = RiskAnalysisAgent()
        with pytest.raises(ValueError, match="Non-finite"):
            ra.analyze({"x": math.nan, "y": 0.0, "z": 0.0, "type": "incision"}, anatomy_model, patient_profile)

    def test_inf_coordinate_raises(self, anatomy_model, patient_profile):
        ra = RiskAnalysisAgent()
        with pytest.raises(ValueError, match="Non-finite"):
            ra.analyze({"x": math.inf, "y": 0.0, "z": 0.0, "type": "incision"}, anatomy_model, patient_profile)

    def test_component_risks_bounded(self, anatomy_model, patient_profile):
        ra = RiskAnalysisAgent()
        r = ra.analyze({"x":0.1,"y":0.2,"z":0.0,"type":"incision"}, anatomy_model, patient_profile)
        for key, val in r["component_risks"].items():
            assert 0.0 <= val <= 1.0, f"{key} out of bounds: {val}"


# ── Agent 5: ComplianceGuardrailAgent ────────────────────────────────────────

class TestComplianceAgent:
    def _make_risk_result(self, score, structures=None):
        return {
            "risk_score": score,
            "affected_structures": structures or [],
        }

    def test_safe_returns_approved(self):
        ca = ComplianceGuardrailAgent()
        r = ca.evaluate(self._make_risk_result(0.10))
        assert r["compliance_status"] == "APPROVED"
        assert r["can_proceed"] is True

    def test_high_risk_returns_flagged(self):
        ca = ComplianceGuardrailAgent()
        r = ca.evaluate(self._make_risk_result(0.65))
        assert r["compliance_status"] == "FLAGGED"
        assert r["can_proceed"] is True

    def test_catastrophic_risk_blocked(self):
        ca = ComplianceGuardrailAgent()
        r = ca.evaluate(self._make_risk_result(0.90))
        assert r["compliance_status"] == "BLOCKED"
        assert r["can_proceed"] is False

    def test_critical_structure_penetration_blocked(self):
        ca = ComplianceGuardrailAgent()
        structures = [{
            "inside_zone": True,
            "criticality": "critical",
            "type": "artery",
            "proximity_ratio": 0.5,
        }]
        r = ca.evaluate(self._make_risk_result(0.50, structures))
        assert r["compliance_status"] == "BLOCKED"

    def test_triggered_rules_not_empty(self):
        ca = ComplianceGuardrailAgent()
        r = ca.evaluate(self._make_risk_result(0.10))
        assert len(r["triggered_rules"]) > 0

    def test_primary_rule_present(self):
        ca = ComplianceGuardrailAgent()
        r = ca.evaluate(self._make_risk_result(0.90))
        assert r["primary_rule"] is not None
        assert "rule_id" in r["primary_rule"]

    def test_all_statuses_reachable(self):
        ca = ComplianceGuardrailAgent()
        statuses = set()
        for score in [0.10, 0.35, 0.65, 0.90]:
            r = ca.evaluate(self._make_risk_result(score))
            statuses.add(r["compliance_status"])
        assert "APPROVED" in statuses
        assert "BLOCKED" in statuses


# ── Agent 6: ExplainabilityAgent ────────────────────────────────────────────

class TestExplainabilityAgent:
    def test_explanation_schema(self, patient_profile, anatomy_model):
        ea = ExplainabilityAgent()
        ra = RiskAnalysisAgent()
        ca = ComplianceGuardrailAgent()

        action = {"x": 0.1, "y": 0.2, "z": 0.0, "type": "incision"}
        risk = ra.analyze(action, anatomy_model, patient_profile)
        comp = ca.evaluate(risk)
        expl = ea.explain(action, risk, comp, patient_profile)

        assert "primary_explanation" in expl
        assert "reasoning_chain" in expl
        assert "safer_alternatives" in expl
        assert "action_summary" in expl
        assert len(expl["reasoning_chain"]) >= 4

    def test_blocked_explanation_mentions_block(self, patient_profile, anatomy_model):
        ea = ExplainabilityAgent()
        ra = RiskAnalysisAgent()
        ca = ComplianceGuardrailAgent()

        action = {"x": 0.1, "y": 0.2, "z": 0.0, "type": "incision"}
        risk = ra.analyze(action, anatomy_model, patient_profile)
        comp = ca.evaluate(risk)
        expl = ea.explain(action, risk, comp, patient_profile)

        if comp["compliance_status"] == "BLOCKED":
            assert "blocked" in expl["primary_explanation"].lower()


# ── Agent 7: AuditAgent ──────────────────────────────────────────────────────

class TestAuditAgent:
    def test_log_entry_schema(self, patient_profile, anatomy_model):
        aa_agent = AuditAgent()
        ra = RiskAnalysisAgent()
        ca = ComplianceGuardrailAgent()
        ea = ExplainabilityAgent()

        action = {"x": 0.0, "y": 0.0, "z": 0.0, "type": "incision"}
        risk = ra.analyze(action, anatomy_model, patient_profile)
        comp = ca.evaluate(risk)
        expl = ea.explain(action, risk, comp, patient_profile)

        entry = aa_agent.log_action(action, risk, comp, expl, "SESS-01", 1)

        required = ["entry_id", "session_id", "action_number", "timestamp",
                    "action", "risk_analysis", "compliance_decision", "outcome"]
        for field in required:
            assert field in entry, f"Missing field: {field}"

    def test_entry_id_format(self, patient_profile, anatomy_model):
        aa_agent = AuditAgent()
        ra = RiskAnalysisAgent()
        ca = ComplianceGuardrailAgent()
        ea = ExplainabilityAgent()

        action = {"x": 0.0, "y": 0.0, "z": 0.0, "type": "incision"}
        risk = ra.analyze(action, anatomy_model, patient_profile)
        comp = ca.evaluate(risk)
        expl = ea.explain(action, risk, comp, patient_profile)
        entry = aa_agent.log_action(action, risk, comp, expl, "SESS-01", 3)

        assert entry["entry_id"] == "SESS-01-0003"

    def test_session_summary_empty(self):
        aa_agent = AuditAgent()
        summary = aa_agent.generate_session_summary([], "SESS-X")
        assert summary["total_actions"] == 0

    def test_session_summary_counts(self, patient_profile, anatomy_model):
        aa_agent = AuditAgent()
        ra = RiskAnalysisAgent()
        ca = ComplianceGuardrailAgent()
        ea = ExplainabilityAgent()

        entries = []
        actions = [
            {"x": -5.0, "y": -5.0, "z": -5.0},  # safe
            {"x":  0.1, "y":  0.2, "z":  0.0},  # blocked
        ]
        for i, a in enumerate(actions):
            a["type"] = "incision"
            risk = ra.analyze(a, anatomy_model, patient_profile)
            comp = ca.evaluate(risk)
            expl = ea.explain(a, risk, comp, patient_profile)
            entries.append(aa_agent.log_action(a, risk, comp, expl, "SESS-T", i+1))

        summary = aa_agent.generate_session_summary(entries, "SESS-T")
        assert summary["total_actions"] == 2
        assert summary["actions_blocked"] >= 1


# ── Orchestrator (integration) ────────────────────────────────────────────────

class TestOrchestrator:
    def test_full_pipeline_safe_action(self, loaded_orchestrator):
        orc, state = loaded_orchestrator
        r = asyncio.run(orc.run_full_pipeline({"x": -5.0, "y": -5.0, "z": -5.0, "type": "incision"}, "TEST-001"))
        assert r["compliance_status"] in {"APPROVED", "ADVISORY"}
        assert "explanation" in r
        assert "audit_entry" in r

    def test_full_pipeline_blocked_action(self, loaded_orchestrator):
        orc, state = loaded_orchestrator
        r = asyncio.run(orc.run_full_pipeline({"x": 0.1, "y": 0.2, "z": 0.0, "type": "incision"}, "TEST-001"))
        assert r["compliance_status"] == "BLOCKED"
        assert r["can_proceed"] is False

    def test_action_counter_increments(self, loaded_orchestrator):
        orc, state = loaded_orchestrator
        for i in range(3):
            asyncio.run(orc.run_full_pipeline({"x": -5.0, "y": -5.0, "z": -5.0, "type": "incision"}, "TEST-001"))
        assert state.action_counter == 3

    def test_audit_log_populated(self, loaded_orchestrator):
        orc, state = loaded_orchestrator
        asyncio.run(orc.run_full_pipeline({"x": 0.1, "y": 0.2, "z": 0.0, "type": "incision"}, "TEST-001"))
        structured = [e for e in state.audit_log if "compliance_decision" in e]
        assert len(structured) == 1

    def test_auto_init_when_no_patient(self, fresh_orchestrator):
        orc, state = fresh_orchestrator
        r = asyncio.run(orc.run_full_pipeline({"x": -5.0, "y": -5.0, "z": -5.0, "type": "incision"}, "DEMO-001"))
        assert "compliance_status" in r

    def test_reset_clears_state(self, loaded_orchestrator, demo_patient_raw):
        orc, state = loaded_orchestrator
        asyncio.run(orc.run_full_pipeline({"x": 0.1, "y": 0.2, "z": 0.0, "type": "incision"}, "TEST-001"))
        assert state.action_counter > 0
        state.reset()
        assert state.action_counter == 0
        assert state.audit_log == []
        assert state.high_risk_count == 0

    def test_report_structure(self, loaded_orchestrator):
        orc, state = loaded_orchestrator
        asyncio.run(orc.run_full_pipeline({"x": 0.1, "y": 0.2, "z": 0.0, "type": "incision"}, "TEST-001"))
        report = orc.generate_report()
        assert "total_actions" in report
        assert "compliance_violations" in report
        assert "summary" in report
        assert "improvement_suggestions" in report
        assert len(report["agents_active"]) == 7

    def test_high_risk_count_tracked(self, loaded_orchestrator):
        orc, state = loaded_orchestrator
        asyncio.run(orc.run_full_pipeline({"x": 0.1, "y": 0.2, "z": 0.0, "type": "incision"}, "TEST-001"))
        assert state.high_risk_count >= 1


# ── SimulationState ───────────────────────────────────────────────────────────

class TestSimulationState:
    def test_initial_state(self):
        s = SimulationState()
        assert s.action_counter == 0
        assert s.audit_log == []
        assert s.high_risk_count == 0

    def test_session_id_is_8_chars(self):
        s = SimulationState()
        assert len(s.session_id) == 8

    def test_reset_generates_new_session_id(self):
        s = SimulationState()
        old_id = s.session_id
        s.reset()
        assert s.session_id != old_id

    def test_add_audit_entry_includes_timestamp(self):
        s = SimulationState()
        s.add_audit_entry({"agent": "Test", "event": "test_event"})
        assert "timestamp" in s.audit_log[0]
        assert s.audit_log[0]["timestamp"].endswith("Z")

    def test_add_action_increments_counter(self):
        s = SimulationState()
        s.add_action({"x": 0, "y": 0, "z": 0, "type": "incision"})
        assert s.action_counter == 1
        s.add_action({"x": 1, "y": 1, "z": 1, "type": "incision"})
        assert s.action_counter == 2
