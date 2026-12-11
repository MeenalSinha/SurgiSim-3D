"""Scenario 12: Database Outage — readiness returns 503, simulate fails safely, recovery restores 200."""
from __future__ import annotations

import importlib
import pytest
from httpx import ASGITransport, AsyncClient

from core.config import Settings, reset_settings_cache
from core.database import close_db, init_db


@pytest.mark.asyncio
async def test_database_outage_returns_503_and_recovers(tmp_path, monkeypatch):
    db_file = tmp_path / "fi_db_outage.db"
    db_url = f"sqlite+aiosqlite:///{db_file.as_posix()}"
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("QNX_BRIDGE_ENABLED", "false")
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", "DbOutageAdmin!2026")
    monkeypatch.setenv("DATABASE_URL", db_url)
    reset_settings_cache()

    import main as main_mod
    importlib.reload(main_mod)

    async with main_mod.lifespan(main_mod.app):
        transport = ASGITransport(app=main_mod.app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            tok = (await client.post("/v1/token", data={"username": "admin", "password": "DbOutageAdmin!2026"})).json()["access_token"]
            hdr = {"Authorization": f"Bearer {tok}"}

            # Inject database outage
            await close_db()
            r_hlt = await client.get("/v1/health")
            assert r_hlt.status_code == 503
            assert r_hlt.json()["database"]["status"] == "unavailable"

            r_sim = await client.post("/v1/simulate", json={"x": -5.0, "y": -5.0, "z": -5.0}, headers=hdr)
            # Auth record lookup or persistence fails closed during DB outage (503 or 401; never 200)
            assert r_sim.status_code in {401, 503}

            # Recover database
            await init_db(settings=Settings(database_url=db_url, app_env="test", qnx_bridge_enabled=False), run_migrations=False)
            assert (await client.get("/v1/health")).status_code == 200
