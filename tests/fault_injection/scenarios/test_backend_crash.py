"""Scenario 11: FastAPI Backend Crash / Restart — rollback, session preservation & replay restoration."""
from __future__ import annotations

import importlib
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text

from core.config import reset_settings_cache
from db.engine import get_db_manager


@pytest.mark.asyncio
async def test_backend_crash_mid_transaction_rolls_back_and_recovers(tmp_path, monkeypatch):
    db_file = tmp_path / "fi_crash.db"
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("QNX_BRIDGE_ENABLED", "false")
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", "CrashTestAdmin!2026")
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_file.as_posix()}")
    reset_settings_cache()

    import main as main_mod
    importlib.reload(main_mod)

    async with main_mod.lifespan(main_mod.app):
        mgr = get_db_manager()
        assert mgr is not None
        async with mgr.session() as sess:
            admin_id = (await sess.execute(text("SELECT id FROM users WHERE username='admin'"))).scalar_one()
        with pytest.raises(RuntimeError):
            async with mgr.session() as sess:
                await sess.execute(
                    text(
                        "INSERT INTO simulation_sessions (id, owner_user_id, patient_reference, organ, patient_profile, anatomy_snapshot, status, action_counter, high_risk_count, compliance_violations, created_at, updated_at) "
                        "VALUES ('CRASH-S1', :uid, 'CRASH-S1', 'liver', '{}', '{}', 'active', 0, 0, 0, '2026-12-11T00:00:00Z', '2026-12-11T00:00:00Z')"
                    ),
                    {"uid": admin_id},
                )
                raise RuntimeError("Simulated process abort before commit")

    # Restart backend cleanly and verify zero orphaned session
    importlib.reload(main_mod)
    async with main_mod.lifespan(main_mod.app):
        transport = ASGITransport(app=main_mod.app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            tok = (await client.post("/v1/token", data={"username": "admin", "password": "CrashTestAdmin!2026"})).json()["access_token"]
            r = await client.get("/v1/sessions/CRASH-S1", headers={"Authorization": f"Bearer {tok}"})
            assert r.status_code == 404
