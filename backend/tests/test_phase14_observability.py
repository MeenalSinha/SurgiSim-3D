"""Phase 14 Observability Tests: Correlation Flow, Durable Report, Reconstruction, Deep Health."""
from __future__ import annotations

import httpx
import pytest

from core.config import reset_settings_cache
from core.database import close_db, create_user
from core.security import get_password_hash


@pytest.mark.asyncio
async def test_correlation_reconstruction_durable_report_and_deep_health(tmp_path, monkeypatch):
    db_file = tmp_path / "phase14.db"
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_file.as_posix()}")
    monkeypatch.setenv("QNX_BRIDGE_ENABLED", "false")
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", "AdminObservability123!")
    monkeypatch.setenv("JWT_SECRET", "k" * 40)
    reset_settings_cache()

    import main as main_mod

    async with main_mod.lifespan(main_mod.app):
        await create_user("res_obs", get_password_hash("ResearchObs123!"), "Obs Researcher", "researcher")
        await create_user("res_other", get_password_hash("ResearchOther123!"), "Other Researcher", "researcher")

        transport = httpx.ASGITransport(app=main_mod.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            r_tok = await client.post("/v1/token", data={"username": "res_obs", "password": "ResearchObs123!"})
            tok_obs = r_tok.json()["access_token"]
            hdr_obs = {"Authorization": f"Bearer {tok_obs}"}

            r_tok2 = await client.post("/v1/token", data={"username": "res_other", "password": "ResearchOther123!"})
            hdr_other = {"Authorization": f"Bearer {r_tok2.json()['access_token']}"}

            # 1. Deep health reports DB healthy & QNX disabled_by_config cleanly
            r_health = await client.get("/v1/health")
            assert r_health.status_code == 200
            h = r_health.json()
            assert h["database"]["status"] == "healthy"
            assert h["qnx_bridge"]["enabled"] is False

            # 2. List configured organs & create custom brain session
            r_organs = await client.get("/v1/organs", headers=hdr_obs)
            assert r_organs.status_code == 200
            assert {o["id"] for o in r_organs.json()["organs"]} >= {"liver", "brain", "kidney"}

            r_sess = await client.post("/v1/sessions", json={"session_id": "OBS-BRAIN-1", "organ": "brain", "age": 48}, headers=hdr_obs)
            assert r_sess.status_code == 200

            # 3. Execute action with explicit X-Request-ID correlation header
            r_sim = await client.post(
                "/v1/simulate",
                json={"x": -5.0, "y": -5.0, "z": -5.0, "patient_id": "OBS-BRAIN-1"},
                headers={**hdr_obs, "X-Request-ID": "CORR-TRACE-99"},
            )
            assert r_sim.status_code == 200
            sim_data = r_sim.json()
            assert sim_data["correlation_id"] == "CORR-TRACE-99"

            # 4. Reconstruct complete trace by correlation_id
            r_rec = await client.get("/v1/audit/reconstruct/CORR-TRACE-99", headers=hdr_obs)
            assert r_rec.status_code == 200
            trace = r_rec.json()
            assert trace["chain_complete"] is True
            assert trace["action"]["action_number"] == 1
            assert trace["final_arbitration"]["final_decision"] == "APPROVED"
            assert len(trace["audit_events"]) == 1
            assert len(trace["system_events"]) >= 1

            # 5. Cross-user reconstruction & report rejected (403)
            assert (await client.get("/v1/audit/reconstruct/CORR-TRACE-99", headers=hdr_other)).status_code == 403
            assert (await client.get("/v1/report?patient_id=OBS-BRAIN-1", headers=hdr_other)).status_code == 403

            # 6. Durable report reconstructed from persistent DB tables
            r_rep = await client.get("/v1/report?patient_id=OBS-BRAIN-1", headers=hdr_obs)
            assert r_rep.status_code == 200
            rep = r_rep.json()
            assert rep["data_source"] == "persistent_database"
            assert rep["total_actions"] == 1
            assert rep["action_history"][0]["correlation_id"] == "CORR-TRACE-99"
            assert rep["qnx_summary"]["total_evaluations"] == 1

            # 7. DB outage makes /v1/health return 503 unhealthy
            await close_db()
            r_down = await client.get("/v1/health")
            assert r_down.status_code == 503
            assert r_down.json()["status"] == "unhealthy"


@pytest.mark.asyncio
async def test_request_id_sanitization_system_events_immutability_and_partial_trace(tmp_path, monkeypatch):
    from httpx import ASGITransport, AsyncClient
    import importlib
    from sqlalchemy import text
    from core.config import get_settings
    from core.database import get_db_manager

    db_file = tmp_path / "p14_obs_audit.db"
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("QNX_BRIDGE_ENABLED", "false")
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", "ObsStrongPassword!123")
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_file.as_posix()}")
    get_settings.cache_clear()

    import main as main_mod
    importlib.reload(main_mod)
    app = main_mod.app

    async with main_mod.lifespan(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # Malformed / log-injection X-Request-ID is replaced with a safe 32-char UUIDv4 hex
            r_bad_id = await client.get("/v1/health/live", headers={"X-Request-ID": "bad\nid;drop"})
            assert r_bad_id.status_code == 200
            returned_id = r_bad_id.headers.get("x-request-id", "")
            assert len(returned_id) == 32 and returned_id.isalnum()

            # Valid X-Request-ID is preserved
            r_good_id = await client.get("/v1/health/live", headers={"X-Request-ID": "req-valid-12345"})
            assert r_good_id.headers.get("x-request-id") == "req-valid-12345"

            adm_tok = (
                await client.post("/v1/token", data={"username": "admin", "password": "ObsStrongPassword!123"})
            ).json()["access_token"]
            adm_hdr = {"Authorization": f"Bearer {adm_tok}"}

            # system_events table rejects UPDATE and DELETE at the database trigger level
            mgr = get_db_manager()
            async with mgr.session() as sess:
                await sess.execute(
                    text(
                        "INSERT INTO system_events (id, source, severity, event_type, correlation_id, actor_username, details, created_at) "
                        "VALUES ('se-imm-1', 'test', 'INFO', 'PARTIAL_ONLY', 'corr-partial-only', 'admin', '{}', '2026-12-10T00:00:00Z')"
                    )
                )
                await sess.commit()

            with pytest.raises(Exception):
                async with mgr.session() as sess:
                    await sess.execute(text("UPDATE system_events SET severity='ERROR' WHERE id='se-imm-1'"))
            with pytest.raises(Exception):
                async with mgr.session() as sess:
                    await sess.execute(text("DELETE FROM system_events WHERE id='se-imm-1'"))

            # Partial trace reconstruction reports explicit missing_links
            r_partial = await client.get("/v1/audit/reconstruct/corr-partial-only", headers=adm_hdr)
            assert r_partial.status_code == 200
            pdata = r_partial.json()
            assert pdata["chain_complete"] is False
            assert pdata["partial_trace"] is True
            assert "proposed_action" in pdata["missing_links"]


@pytest.mark.asyncio
async def test_missing_qnx_telemetry_persists_null_and_populates_durable_report_metrics(tmp_path, monkeypatch):
    from httpx import ASGITransport, AsyncClient
    import importlib
    from core.config import get_settings

    db_file = tmp_path / "p14_null_telemetry.db"
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("QNX_BRIDGE_ENABLED", "false")
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", "ObsNullTelemetry!123")
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_file.as_posix()}")
    get_settings.cache_clear()

    import main as main_mod
    importlib.reload(main_mod)
    app = main_mod.app

    async with main_mod.lifespan(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            tok = (
                await client.post("/v1/token", data={"username": "admin", "password": "ObsNullTelemetry!123"})
            ).json()["access_token"]
            hdr = {"Authorization": f"Bearer {tok}"}

            r_sim = await client.post("/v1/simulate", json={"x": 0.1, "y": 0.2, "z": 0.0}, headers=hdr)
            assert r_sim.status_code == 200

            r_rep = await client.get("/v1/report", headers=hdr)
            assert r_rep.status_code == 200
            rep = r_rep.json()
            assert rep["action_history"][0]["qnx_duration_ns"] is None
            assert rep["action_history"][0]["qnx_deadline_met"] is None
            assert rep["action_history"][0]["telemetry_available"] is False
            assert rep["qnx_summary"]["deadline_misses"] == 0
            assert rep["qnx_summary"]["telemetry_missing_count"] == 1
            assert isinstance(rep["summary"]["average_risk_score"], float)
            assert isinstance(rep["summary"]["peak_risk_score"], float)
            assert "safety_summary" in rep["summary"]
