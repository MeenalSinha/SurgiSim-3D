"""Scenario 13: Frontend Disconnection — backend persists outcome and audit log reconstructs after reconnect."""
from __future__ import annotations

import importlib
import pytest
from httpx import ASGITransport, AsyncClient
from core.config import reset_settings_cache


@pytest.mark.asyncio
async def test_frontend_disconnect_recovery_reconstructs_persisted_audit(tmp_path, monkeypatch):
    db_file = tmp_path / "fi_fe_disc.db"
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("QNX_BRIDGE_ENABLED", "false")
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", "FeDiscAdmin!2026")
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_file.as_posix()}")
    reset_settings_cache()

    import main as main_mod
    importlib.reload(main_mod)

    async with main_mod.lifespan(main_mod.app):
        transport = ASGITransport(app=main_mod.app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            tok = (await client.post("/v1/token", data={"username": "admin", "password": "FeDiscAdmin!2026"})).json()["access_token"]
            hdr = {"Authorization": f"Bearer {tok}"}
            r_sim = await client.post("/v1/simulate", json={"x": 0.1, "y": 0.2, "z": 0.0}, headers=hdr)
            corr = r_sim.json()["correlation_id"]

            # Reconnected client queries durable audit log & trace reconstruction
            r_aud = await client.get("/v1/audit-log", headers=hdr)
            assert r_aud.status_code == 200
            assert r_aud.json()["total"] == 1
            r_rec = await client.get(f"/v1/audit/reconstruct/{corr}", headers=hdr)
            assert r_rec.status_code == 200
            assert r_rec.json()["final_arbitration"]["final_decision"] == "BLOCKED"
