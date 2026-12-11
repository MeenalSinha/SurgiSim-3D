"""Phase 15 Integration (Tier: Host + DB): Correlation & Audit Reconstruction."""
from __future__ import annotations

import importlib
import pytest
from httpx import ASGITransport, AsyncClient

from core.config import reset_settings_cache


@pytest.mark.asyncio
async def test_audit_reconstruction_complete_and_malformed_id_rejected(tmp_path, monkeypatch):
    db_file = tmp_path / "p15_recon.db"
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("QNX_BRIDGE_ENABLED", "false")
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", "Phase15Recon!123")
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_file.as_posix()}")
    reset_settings_cache()

    import main as main_mod
    importlib.reload(main_mod)

    async with main_mod.lifespan(main_mod.app):
        transport = ASGITransport(app=main_mod.app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            tok = (await client.post("/v1/token", data={"username": "admin", "password": "Phase15Recon!123"})).json()["access_token"]
            hdr = {"Authorization": f"Bearer {tok}"}

            r_sim = await client.post("/v1/simulate", json={"x": -5.0, "y": -5.0, "z": -5.0}, headers=hdr)
            assert r_sim.status_code == 200
            corr_id = r_sim.json()["correlation_id"]

            r_trace = await client.get(f"/v1/audit/reconstruct/{corr_id}", headers=hdr)
            assert r_trace.status_code == 200
            assert r_trace.json()["chain_complete"] is True
            assert r_trace.json()["missing_links"] == []

            assert (await client.get("/v1/audit/reconstruct/nonexistent-corr-id", headers=hdr)).status_code == 404
