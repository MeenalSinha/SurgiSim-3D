"""Phase 15 Integration (Tier: Host + DB + QNX_TEST_DOUBLE): End-to-End Authenticated Workflow."""
from __future__ import annotations

import importlib
import pytest
from httpx import ASGITransport, AsyncClient

from core.config import reset_settings_cache
from tests.integration.conftest import QnxTestDoubleServer, TEST_HMAC_KEY, TEST_POLICY_SHA


@pytest.mark.asyncio
async def test_full_authenticated_simulation_workflow_with_qnx_double(tmp_path, monkeypatch):
    srv = QnxTestDoubleServer()
    port = await srv.start()
    db_file = tmp_path / "p15_full_wf.db"

    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_file.as_posix()}")
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", "Phase15AdminPass!123")
    monkeypatch.setenv("QNX_BRIDGE_ENABLED", "true")
    monkeypatch.setenv("QNX_GATEWAY_HOST", "127.0.0.1")
    monkeypatch.setenv("QNX_GATEWAY_PORT", str(port))
    monkeypatch.setenv("QNX_IPC_HMAC_KEY", TEST_HMAC_KEY.decode("ascii"))
    monkeypatch.setenv("QNX_EXPECTED_POLICY_VERSION", "1.0.0")
    monkeypatch.setenv("QNX_EXPECTED_POLICY_SHA256", TEST_POLICY_SHA)
    reset_settings_cache()

    import main as main_mod
    importlib.reload(main_mod)

    try:
        async with main_mod.lifespan(main_mod.app):
            transport = ASGITransport(app=main_mod.app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                tok = (
                    await client.post("/v1/token", data={"username": "admin", "password": "Phase15AdminPass!123"})
                ).json()["access_token"]
                hdr = {"Authorization": f"Bearer {tok}"}

                # Organ catalog + session create
                organs = (await client.get("/v1/organs", headers=hdr)).json()["organs"]
                assert any(o["id"] == "liver" for o in organs)
                r_sess = await client.post("/v1/sessions", json={"session_id": "P15-S1", "organ": "liver"}, headers=hdr)
                assert r_sess.status_code == 200

                # Safe action -> QNX ALLOW + Analytical APPROVED
                r_ok = await client.post(
                    "/v1/simulate",
                    json={"x": -5.0, "y": -5.0, "z": -5.0, "patient_id": "P15-S1"},
                    headers=hdr,
                )
                assert r_ok.status_code == 200
                d_ok = r_ok.json()
                assert d_ok["compliance_status"] == "APPROVED"
                assert d_ok["can_proceed"] is True
                assert d_ok["arbitration"]["qnx_outcome"] == "ALLOW"

                # Critical zone -> QNX BLOCK preserved
                r_blk = await client.post(
                    "/v1/simulate",
                    json={"x": 0.1, "y": 0.2, "z": 0.0, "patient_id": "P15-S1"},
                    headers=hdr,
                )
                assert r_blk.status_code == 200
                d_blk = r_blk.json()
                assert d_blk["compliance_status"] == "BLOCKED"
                assert d_blk["can_proceed"] is False

                # Audit reconstruction & durable report
                r_rec = await client.get(f"/v1/audit/reconstruct/{d_blk['correlation_id']}", headers=hdr)
                assert r_rec.status_code == 200
                assert r_rec.json()["chain_complete"] is True
                assert r_rec.json()["qnx_decision"]["processing_duration_ns"] == 18500

                r_rep = await client.get("/v1/report?patient_id=P15-S1", headers=hdr)
                assert r_rep.status_code == 200
                rep = r_rep.json()
                assert rep["total_actions"] == 2
                assert rep["qnx_summary"]["allow_count"] == 1
                assert rep["qnx_summary"]["block_count"] == 1
    finally:
        await srv.stop()
