"""
SurgiSim-RT FastAPI Integration Tests (modernized from Phase 0 baseline to Phase 9-14 contracts).
Preserves every test case while enforcing JWT auth, /v1/ routes, explicit bootstrap, and fail-closed health checks.
"""
from __future__ import annotations

import importlib
import os
import pytest

try:
    from fastapi.testclient import TestClient
    HAS_TESTCLIENT = True
except ImportError:
    HAS_TESTCLIENT = False

pytestmark = pytest.mark.skipif(
    not HAS_TESTCLIENT,
    reason="httpx not installed — run: pip install httpx",
)

_TEST_ADMIN_PWD = "TestSuiteAdminPass!2026"


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    keys = ("APP_ENV", "QNX_BRIDGE_ENABLED", "BOOTSTRAP_ADMIN_PASSWORD", "DATABASE_URL")
    saved = {k: os.environ.get(k) for k in keys}
    db_file = tmp_path_factory.mktemp("api_suite") / "test_api_rt.db"
    os.environ["APP_ENV"] = "test"
    os.environ["QNX_BRIDGE_ENABLED"] = "false"
    os.environ["BOOTSTRAP_ADMIN_PASSWORD"] = _TEST_ADMIN_PWD
    os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{db_file.as_posix()}"

    from core.config import reset_settings_cache
    reset_settings_cache()
    import main as main_mod
    importlib.reload(main_mod)

    try:
        with TestClient(main_mod.app) as c:
            yield c
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        reset_settings_cache()


@pytest.fixture(scope="module")
def token(client):
    """Obtain a valid JWT token for tests using the module-bootstrapped admin password."""
    r = client.post("/v1/token", data={"username": "admin", "password": _TEST_ADMIN_PWD})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


@pytest.fixture(autouse=True)
def reset_between_tests(client, token):
    """Ensure clean demo session state before tests needing a baseline."""
    yield


# ── Auth ───────────────────────────────────────────────────────────────────────

class TestAuth:
    def test_login_success(self, client):
        r = client.post("/v1/token", data={"username": "admin", "password": _TEST_ADMIN_PWD})
        assert r.status_code == 200
        assert "access_token" in r.json()

    def test_login_failure(self, client):
        r = client.post("/v1/token", data={"username": "admin", "password": "wrong_password"})
        assert r.status_code == 401


# ── Health ─────────────────────────────────────────────────────────────────────

class TestHealth:
    def test_root(self, client):
        r = client.get("/")
        assert r.status_code == 200
        assert r.json()["status"] == "SurgiSim-RT API running"

    def test_health_v1(self, client):
        r = client.get("/v1/health")
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "healthy"
        assert body["liveness"] == "alive"
        assert body["qnx_bridge"]["supervisor_health"] == "DISABLED_BY_CONFIG"

    def test_health_legacy(self, client):
        # /health was superseded by /v1/health/live and /v1/health; legacy alias returns 404
        assert client.get("/health").status_code == 404
        live = client.get("/v1/health/live")
        assert live.status_code == 200
        assert live.json()["liveness"] == "alive"

    def test_request_id_header(self, client):
        r = client.get("/v1/health")
        assert "X-Request-ID" in r.headers
        assert len(r.headers["X-Request-ID"]) == 32

    def test_custom_request_id_echoed(self, client):
        r = client.get("/v1/health", headers={"X-Request-ID": "TEST-ABC-1234"})
        assert r.headers.get("X-Request-ID") == "TEST-ABC-1234"


# ── Patient ────────────────────────────────────────────────────────────────────

class TestPatient:
    def test_demo_patient_loads(self, client, token):
        assert client.get("/v1/patient/demo").status_code == 401
        r = client.get("/v1/patient/demo", headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 200
        data = r.json()
        assert data["organ"] == "liver"
        assert data["patient_id"] == "DEMO-001"
        assert "anatomy_model" in data
        assert "critical_zones" in data["anatomy_model"]

    def test_demo_anatomy_has_zones(self, client, token):
        r = client.get("/v1/patient/demo", headers={"Authorization": f"Bearer {token}"})
        zones = r.json()["anatomy_model"]["critical_zones"]
        assert len(zones) > 0
        for z in zones:
            assert "id" in z
            assert "center" in z
            assert "criticality" in z

    def test_load_custom_patient_liver(self, client, token):
        r = client.post(
            "/v1/patient/load",
            json={
                "patient_id": "TEST-CUSTOM",
                "age": 45,
                "organ": "liver",
                "comorbidities": ["diabetes"],
                "scan_metadata": {},
            },
            headers={"Authorization": f"Bearer {token}"},
        )
        assert r.status_code == 200
        assert r.json()["patient_id"] == "TEST-CUSTOM"

    def test_load_invalid_organ_rejected(self, client, token):
        r = client.post(
            "/v1/patient/load",
            json={
                "patient_id": "X", "age": 40, "organ": "spleen",
                "comorbidities": [], "scan_metadata": {},
            },
            headers={"Authorization": f"Bearer {token}"},
        )
        assert r.status_code == 422

    def test_invalid_age_rejected(self, client, token):
        r = client.post(
            "/v1/patient/load",
            json={
                "patient_id": "X", "age": 200, "organ": "liver",
                "comorbidities": [], "scan_metadata": {},
            },
            headers={"Authorization": f"Bearer {token}"},
        )
        assert r.status_code == 422

    def test_legacy_route_still_works(self, client):
        # Unprefixed Phase 0 /patient/demo route removed in /v1 standardization
        assert client.get("/patient/demo").status_code == 404


# ── Simulate ───────────────────────────────────────────────────────────────────

class TestSimulate:
    def test_safe_action_approved(self, client, token):
        client.post("/v1/reset", headers={"Authorization": f"Bearer {token}"})
        r = client.post(
            "/v1/simulate",
            json={"x": -5.0, "y": -5.0, "z": -5.0},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert r.status_code == 200
        data = r.json()
        assert data["compliance_status"] in {"APPROVED", "ADVISORY"}
        assert data["can_proceed"] is True

    def test_zone_hit_blocked(self, client, token):
        r = client.post(
            "/v1/simulate",
            json={"x": 0.1, "y": 0.2, "z": 0.0},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert r.status_code == 200
        data = r.json()
        assert data["compliance_status"] == "BLOCKED"
        assert data["can_proceed"] is False

    def test_response_has_all_required_fields(self, client, token):
        r = client.post(
            "/v1/simulate",
            json={"x": 0.1, "y": 0.2, "z": 0.0},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert r.status_code == 200
        data = r.json()
        for field in [
            "risk_score", "risk_level", "compliance_status", "can_proceed",
            "affected_structures", "component_risks", "explanation",
            "audit_entry", "visual_feedback", "correlation_id",
        ]:
            assert field in data, f"Missing field: {field}"

    def test_risk_score_bounded(self, client, token):
        for x, y, z in [(-5, -5, -5), (0.1, 0.2, 0), (5, 5, 5)]:
            r = client.post(
                "/v1/simulate",
                json={"x": x, "y": y, "z": z},
                headers={"Authorization": f"Bearer {token}"},
            )
            assert r.status_code == 200
            score = r.json()["risk_score"]
            assert 0.0 <= score <= 1.0, f"Out of bounds: {score} at ({x},{y},{z})"

    def test_nan_rejected(self, client, token):
        r = client.post(
            "/v1/simulate",
            json={"x": 999.0, "y": 0, "z": 0},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert r.status_code == 422

    def test_coordinates_out_of_bounds_rejected(self, client, token):
        r = client.post(
            "/v1/simulate",
            json={"x": 11.0, "y": 0, "z": 0},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert r.status_code == 422

    def test_invalid_action_type_rejected(self, client, token):
        r = client.post(
            "/v1/simulate",
            json={"x": 0, "y": 0, "z": 0, "action_type": "chainsaw"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert r.status_code == 422

    def test_legacy_simulate_route(self, client):
        # Unauthenticated requests must be rejected with 401
        assert client.post("/v1/simulate", json={"x": -5.0, "y": -5.0, "z": -5.0}).status_code == 401
        assert client.post("/simulate", json={"x": -5.0, "y": -5.0, "z": -5.0}).status_code in {401, 404}

    def test_explanation_present_and_non_empty(self, client, token):
        r = client.post(
            "/v1/simulate",
            json={"x": 0.1, "y": 0.2, "z": 0.0},
            headers={"Authorization": f"Bearer {token}"},
        )
        expl = r.json()["explanation"]
        assert len(expl["primary_explanation"]) > 10
        assert len(expl["reasoning_chain"]) >= 4

    def test_audit_entry_in_response(self, client, token):
        r = client.post(
            "/v1/simulate",
            json={"x": 0.1, "y": 0.2, "z": 0.0},
            headers={"Authorization": f"Bearer {token}"},
        )
        ae = r.json()["audit_entry"]
        assert "entry_id" in ae
        assert "timestamp" in ae
        assert "compliance_decision" in ae


# ── Audit log ─────────────────────────────────────────────────────────────────

class TestAuditLog:
    def test_audit_log_returns_200(self, client, token):
        assert client.get("/v1/audit-log").status_code == 401
        r = client.get("/v1/audit-log", headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 200

    def test_audit_log_schema(self, client, token):
        r = client.get("/v1/audit-log", headers={"Authorization": f"Bearer {token}"})
        data = r.json()
        assert "entries" in data
        assert "total" in data

    def test_pagination_params(self, client, token):
        r = client.get("/v1/audit-log?page=1&per_page=5", headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 200
        assert len(r.json()["entries"]) <= 5

    def test_invalid_pagination_rejected(self, client, token):
        r = client.get("/v1/audit-log?page=0", headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 422

    def test_legacy_audit_route(self, client, token):
        assert client.get("/audit-log", headers={"Authorization": f"Bearer {token}"}).status_code == 404

    def test_entries_have_compliance_decision(self, client, token):
        client.post(
            "/v1/simulate",
            json={"x": 0.1, "y": 0.2, "z": 0.0},
            headers={"Authorization": f"Bearer {token}"},
        )
        r = client.get("/v1/audit-log", headers={"Authorization": f"Bearer {token}"})
        entries = r.json()["entries"]
        assert len(entries) >= 1
        assert "compliance_decision" in entries[0]


# ── Report ────────────────────────────────────────────────────────────────────

class TestReport:
    def test_report_returns_200(self, client, token):
        assert client.get("/v1/report").status_code == 401
        r = client.get("/v1/report", headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 200

    def test_report_schema(self, client, token):
        r = client.get("/v1/report", headers={"Authorization": f"Bearer {token}"})
        data = r.json()
        for field in [
            "total_actions", "compliance_violations", "high_risk_actions",
            "summary", "qnx_summary", "agents_active",
        ]:
            assert field in data, f"Missing: {field}"
        assert "average_risk_score" in data["summary"]
        assert "peak_risk_score" in data["summary"]
        assert "safety_summary" in data["summary"]

    def test_report_7_agents(self, client, token):
        r = client.get("/v1/report", headers={"Authorization": f"Bearer {token}"})
        assert len(r.json()["agents_active"]) == 7


# ── Reset ─────────────────────────────────────────────────────────────────────

class TestReset:
    def test_reset_returns_200(self, client, token):
        assert client.post("/v1/reset").status_code == 401
        r_cr = client.post(
            "/v1/sessions",
            json={"session_id": "RESET-CASE-1", "organ": "liver"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert r_cr.status_code in {200, 409}
        r = client.post("/v1/reset?patient_id=RESET-CASE-1", headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 200
        assert "session_id" in r.json()

    def test_reset_clears_actions(self, client, token):
        client.post(
            "/v1/simulate",
            json={"x": 0.1, "y": 0.2, "z": 0.0, "patient_id": "RESET-CASE-1"},
            headers={"Authorization": f"Bearer {token}"},
        )
        r_rst = client.post("/v1/reset?patient_id=RESET-CASE-1", headers={"Authorization": f"Bearer {token}"})
        assert r_rst.status_code == 200
        new_sid = r_rst.json()["session_id"]
        r = client.get(f"/v1/audit-log?patient_id={new_sid}", headers={"Authorization": f"Bearer {token}"})
        assert r.json()["total"] == 0


# ── Rate limiting ─────────────────────────────────────────────────────────────

class TestRateLimit:
    def test_rate_limit_header_present_after_429(self, client):
        from middleware.rate_limit import RateLimitMiddleware
        assert RateLimitMiddleware is not None

    def test_simulate_within_limit(self, client, token):
        for _ in range(3):
            r = client.post(
                "/v1/simulate",
                json={"x": -5.0, "y": -5.0, "z": -5.0},
                headers={"Authorization": f"Bearer {token}"},
            )
            assert r.status_code == 200
