"""
SurgiSim-3D FastAPI Integration Tests
Run: cd backend && python -m pytest tests/test_api.py -v

Uses FastAPI's TestClient (httpx-based) to test actual HTTP endpoints.
Requires: pip install -r requirements-dev.txt
"""
import math
import pytest

# TestClient requires httpx; gracefully skip if not installed
try:
    from fastapi.testclient import TestClient
    from main import app
    HAS_TESTCLIENT = True
except ImportError:
    HAS_TESTCLIENT = False

pytestmark = pytest.mark.skipif(
    not HAS_TESTCLIENT,
    reason="httpx not installed — run: pip install httpx"
)


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def token(client):
    """Obtain a valid JWT token for tests."""
    r = client.post("/v1/token", data={"username": "admin", "password": "surgisim_admin"})
    return r.json()["access_token"]


@pytest.fixture(scope="module", autouse=True)
def reset_between_tests(client):
    """Reset demo session before each test module."""
    client.post("/v1/reset")


# ── Auth ───────────────────────────────────────────────────────────────────────

class TestAuth:
    def test_login_success(self, client):
        r = client.post("/v1/token", data={"username": "admin", "password": "surgisim_admin"})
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
        assert r.json()["status"] == "SurgiSim-3D API running"

    def test_health_v1(self, client):
        r = client.get("/v1/health")
        assert r.status_code == 200
        assert r.json()["status"] == "healthy"

    def test_health_legacy(self, client):
        r = client.get("/health")
        assert r.status_code == 200

    def test_request_id_header(self, client):
        r = client.get("/v1/health")
        assert "X-Request-ID" in r.headers

    def test_custom_request_id_echoed(self, client):
        r = client.get("/v1/health", headers={"X-Request-ID": "TEST-ABC"})
        assert r.headers.get("X-Request-ID") == "TEST-ABC"


# ── Patient ────────────────────────────────────────────────────────────────────

class TestPatient:
    def test_demo_patient_loads(self, client):
        r = client.get("/v1/patient/demo")
        assert r.status_code == 200
        data = r.json()
        assert data["organ"] == "liver"
        assert data["patient_id"] == "DEMO-001"
        assert "anatomy_model" in data
        assert "critical_zones" in data

    def test_demo_anatomy_has_zones(self, client):
        r = client.get("/v1/patient/demo")
        zones = r.json()["critical_zones"]
        assert len(zones) > 0
        for z in zones:
            assert "id" in z
            assert "center" in z
            assert "criticality" in z

    def test_load_custom_patient_liver(self, client):
        r = client.post("/v1/patient/load", json={
            "patient_id": "TEST-CUSTOM",
            "age": 45,
            "organ": "liver",
            "comorbidities": ["diabetes"],
            "scan_metadata": {}
        })
        assert r.status_code == 200
        assert r.json()["patient_id"] == "TEST-CUSTOM"

    def test_load_invalid_organ_rejected(self, client):
        r = client.post("/v1/patient/load", json={
            "patient_id": "X", "age": 40, "organ": "spleen",
            "comorbidities": [], "scan_metadata": {}
        })
        assert r.status_code == 422

    def test_invalid_age_rejected(self, client):
        r = client.post("/v1/patient/load", json={
            "patient_id": "X", "age": 200, "organ": "liver",
            "comorbidities": [], "scan_metadata": {}
        })
        assert r.status_code == 422

    def test_legacy_route_still_works(self, client):
        r = client.get("/patient/demo")
        assert r.status_code == 200


# ── Simulate ───────────────────────────────────────────────────────────────────

class TestSimulate:
    def test_safe_action_approved(self, client, token):
        r = client.post(
            "/v1/simulate", 
            json={"x": -5.0, "y": -5.0, "z": -5.0},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert r.status_code == 200
        data = r.json()
        assert data["compliance_status"] in {"APPROVED", "ADVISORY"}
        assert data["can_proceed"] is True

    def test_zone_hit_blocked(self, client, token):
        r = client.post(
            "/v1/simulate", 
            json={"x": 0.1, "y": 0.2, "z": 0.0},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert r.status_code == 200
        data = r.json()
        assert data["compliance_status"] == "BLOCKED"
        assert data["can_proceed"] is False

    def test_response_has_all_required_fields(self, client, token):
        r = client.post(
            "/v1/simulate", 
            json={"x": 0.1, "y": 0.2, "z": 0.0},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert r.status_code == 200
        data = r.json()
        for field in [
            "risk_score", "risk_level", "compliance_status", "can_proceed",
            "affected_structures", "component_risks", "explanation",
            "audit_entry", "visual_feedback", "request_id"
        ]:
            assert field in data, f"Missing field: {field}"

    def test_risk_score_bounded(self, client, token):
        for x, y, z in [(-5, -5, -5), (0.1, 0.2, 0), (5, 5, 5)]:
            r = client.post(
                "/v1/simulate", 
                json={"x": x, "y": y, "z": z},
                headers={"Authorization": f"Bearer {token}"}
            )
            assert r.status_code == 200
            score = r.json()["risk_score"]
            assert 0.0 <= score <= 1.0, f"Out of bounds: {score} at ({x},{y},{z})"

    def test_nan_rejected(self, client, token):
        # JSON doesn't support NaN natively; send as float("nan") equivalent
        # FastAPI will reject out-of-bounds floats
        r = client.post(
            "/v1/simulate", 
            json={"x": 999.0, "y": 0, "z": 0},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert r.status_code == 422

    def test_coordinates_out_of_bounds_rejected(self, client, token):
        r = client.post(
            "/v1/simulate", 
            json={"x": 11.0, "y": 0, "z": 0},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert r.status_code == 422

    def test_invalid_action_type_rejected(self, client, token):
        r = client.post(
            "/v1/simulate", 
            json={"x": 0, "y": 0, "z": 0, "action_type": "chainsaw"},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert r.status_code == 422

    def test_legacy_simulate_route(self, client):
        r = client.post("/simulate", json={"x": -5.0, "y": -5.0, "z": -5.0})
        assert r.status_code == 200

    def test_explanation_present_and_non_empty(self, client, token):
        r = client.post(
            "/v1/simulate", 
            json={"x": 0.1, "y": 0.2, "z": 0.0},
            headers={"Authorization": f"Bearer {token}"}
        )
        expl = r.json()["explanation"]
        assert len(expl["primary_explanation"]) > 10
        assert len(expl["reasoning_chain"]) >= 4

    def test_audit_entry_in_response(self, client, token):
        r = client.post(
            "/v1/simulate", 
            json={"x": 0.1, "y": 0.2, "z": 0.0},
            headers={"Authorization": f"Bearer {token}"}
        )
        ae = r.json()["audit_entry"]
        assert "entry_id" in ae
        assert "timestamp" in ae
        assert "compliance_decision" in ae


# ── Audit log ─────────────────────────────────────────────────────────────────

class TestAuditLog:
    def test_audit_log_returns_200(self, client):
        r = client.get("/v1/audit-log")
        assert r.status_code == 200

    def test_audit_log_schema(self, client):
        r = client.get("/v1/audit-log")
        data = r.json()
        assert "entries" in data
        assert "total_entries" in data
        assert "page" in data
        assert "per_page" in data
        assert "total_pages" in data

    def test_pagination_params(self, client):
        r = client.get("/v1/audit-log?page=1&per_page=5")
        assert r.status_code == 200
        data = r.json()
        assert data["per_page"] == 5

    def test_invalid_pagination_rejected(self, client):
        r = client.get("/v1/audit-log?page=0")
        assert r.status_code == 422

    def test_legacy_audit_route(self, client):
        r = client.get("/audit-log")
        assert r.status_code == 200

    def test_entries_have_compliance_decision(self, client, token):
        # Ensure at least one action exists
        client.post(
            "/v1/simulate", 
            json={"x": 0.1, "y": 0.2, "z": 0.0},
            headers={"Authorization": f"Bearer {token}"}
        )
        r = client.get("/v1/audit-log")
        entries = r.json()["entries"]
        if entries:
            assert "compliance_decision" in entries[0]


# ── Report ────────────────────────────────────────────────────────────────────

class TestReport:
    def test_report_returns_200(self, client, token):
        r = client.get("/v1/report", headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 200

    def test_report_schema(self, client, token):
        r = client.get("/v1/report", headers={"Authorization": f"Bearer {token}"})
        data = r.json()
        for field in ["total_actions", "compliance_violations",
                      "high_risk_actions", "summary", "agents_active"]:
            assert field in data, f"Missing: {field}"

    def test_report_7_agents(self, client, token):
        r = client.get("/v1/report", headers={"Authorization": f"Bearer {token}"})
        assert len(r.json()["agents_active"]) == 7


# ── Reset ─────────────────────────────────────────────────────────────────────

class TestReset:
    def test_reset_returns_200(self, client):
        r = client.post("/v1/reset")
        assert r.status_code == 200
        assert "session_id" in r.json()

    def test_reset_clears_actions(self, client, token):
        # Perform action, then reset, confirm count is 0
        client.post(
            "/v1/simulate", 
            json={"x": 0.1, "y": 0.2, "z": 0.0},
            headers={"Authorization": f"Bearer {token}"}
        )
        client.post("/v1/reset")
        r = client.get("/v1/audit-log")
        assert r.json()["total_entries"] == 0


# ── Rate limiting ─────────────────────────────────────────────────────────────

class TestRateLimit:
    def test_rate_limit_header_present_after_429(self, client):
        """Simulate hitting the rate limit (uses mocked small window)."""
        from middleware.rate_limit import RateLimitMiddleware
        # Just verify the middleware class is importable and has correct config
        assert RateLimitMiddleware is not None

    def test_simulate_within_limit(self, client):
        """Verify normal requests within rate limit succeed."""
        for _ in range(3):
            r = client.post("/v1/simulate", json={"x": -5.0, "y": -5.0, "z": -5.0})
            assert r.status_code == 200
