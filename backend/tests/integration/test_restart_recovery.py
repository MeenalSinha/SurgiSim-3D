"""Phase 15 Integration (Tier: Host + DB + QNX_TEST_DOUBLE): Restart Recovery & Replay High-Water Mark."""
from __future__ import annotations

import importlib
import pytest
from httpx import ASGITransport, AsyncClient

from core.config import reset_settings_cache
from qnx_bridge.exceptions import QnxReplayError
from qnx_bridge.models import ActionProposal, Position3D
from tests.integration.conftest import QnxTestDoubleServer, TEST_HMAC_KEY, TEST_POLICY_SHA


@pytest.mark.asyncio
async def test_backend_restart_restores_replay_floor_and_durable_report(tmp_path, monkeypatch):
    srv = QnxTestDoubleServer()
    port = await srv.start()
    db_file = tmp_path / "p15_restart.db"

    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_file.as_posix()}")
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", "Phase15Restart!123")
    monkeypatch.setenv("QNX_BRIDGE_ENABLED", "true")
    monkeypatch.setenv("QNX_GATEWAY_HOST", "127.0.0.1")
    monkeypatch.setenv("QNX_GATEWAY_PORT", str(port))
    monkeypatch.setenv("QNX_IPC_HMAC_KEY", TEST_HMAC_KEY.decode("ascii"))
    monkeypatch.setenv("QNX_EXPECTED_POLICY_SHA256", TEST_POLICY_SHA)
    reset_settings_cache()

    import main as main_mod
    importlib.reload(main_mod)

    try:
        # Boot 1: Execute 2 simulated actions
        async with main_mod.lifespan(main_mod.app):
            transport = ASGITransport(app=main_mod.app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                tok = (await client.post("/v1/token", data={"username": "admin", "password": "Phase15Restart!123"})).json()["access_token"]
                hdr = {"Authorization": f"Bearer {tok}"}
                await client.post("/v1/sessions", json={"session_id": "RST-S1", "organ": "liver"}, headers=hdr)
                r1 = await client.post("/v1/simulate", json={"x": -5.0, "y": -5.0, "z": -5.0, "patient_id": "RST-S1"}, headers=hdr)
                r2 = await client.post("/v1/simulate", json={"x": 0.1, "y": 0.2, "z": 0.0, "patient_id": "RST-S1"}, headers=hdr)
                assert r1.status_code == 200 and r2.status_code == 200

        # Boot 2: Fresh app & fresh QnxBridgeClient instance reading same DB
        importlib.reload(main_mod)
        async with main_mod.lifespan(main_mod.app):
            bridge = main_mod.app.state.qnx_bridge
            assert bridge is not None
            with pytest.raises(QnxReplayError):
                await bridge.send_action_proposal(
                    ActionProposal(
                        request_id="REPLAY-AFTER-RESTART",
                        sequence_num=2,
                        session_id="RST-S1",
                        action_id="ACT-0002",
                        organ="liver",
                        action_type="incision",
                        position=Position3D(x=-5.0, y=-5.0, z=-5.0),
                        patient_baseline_risk=0.1,
                        request_timestamp_utc="2026-12-11T00:00:00Z",
                    )
                )

            transport = ASGITransport(app=main_mod.app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                tok = (await client.post("/v1/token", data={"username": "admin", "password": "Phase15Restart!123"})).json()["access_token"]
                hdr = {"Authorization": f"Bearer {tok}"}
                rep = (await client.get("/v1/report?patient_id=RST-S1", headers=hdr)).json()
                assert rep["total_actions"] == 2
                assert rep["summary"]["actions_approved"] == 1
                assert rep["summary"]["actions_blocked"] == 1
    finally:
        await srv.stop()
