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
