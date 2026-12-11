"""Phase 15 Integration (Tier: Host + DB): RBAC, Ownership & Admin Guard."""
from __future__ import annotations

import importlib
import pytest
from httpx import ASGITransport, AsyncClient

from core.config import reset_settings_cache
from core.database import create_user
from core.security import get_password_hash


@pytest.mark.asyncio
async def test_security_integration_cross_user_and_rbac(tmp_path, monkeypatch):
    db_file = tmp_path / "p15_sec_int.db"
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("QNX_BRIDGE_ENABLED", "false")
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", "Phase15SecAdmin!123")
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_file.as_posix()}")
    reset_settings_cache()

    import main as main_mod
    importlib.reload(main_mod)

    async with main_mod.lifespan(main_mod.app):
        await create_user("doc_a", get_password_hash("DocASecretPass!123"), role="researcher")
        await create_user("doc_b", get_password_hash("DocBSecretPass!123"), role="researcher")
        await create_user("aud_1", get_password_hash("Aud1SecretPass!123"), role="auditor")

        transport = ASGITransport(app=main_mod.app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            tok_a = (await client.post("/v1/token", data={"username": "doc_a", "password": "DocASecretPass!123"})).json()["access_token"]
            tok_b = (await client.post("/v1/token", data={"username": "doc_b", "password": "DocBSecretPass!123"})).json()["access_token"]
            tok_aud = (await client.post("/v1/token", data={"username": "aud_1", "password": "Aud1SecretPass!123"})).json()["access_token"]

            assert (await client.post("/v1/sessions", json={"session_id": "A-ONLY", "organ": "liver"}, headers={"Authorization": f"Bearer {tok_a}"})).status_code == 200
            assert (await client.get("/v1/sessions/A-ONLY", headers={"Authorization": f"Bearer {tok_b}"})).status_code == 403
            assert (await client.get("/v1/report?patient_id=A-ONLY", headers={"Authorization": f"Bearer {tok_b}"})).status_code == 403
            assert (await client.delete("/v1/sessions/A-ONLY", headers={"Authorization": f"Bearer {tok_b}"})).status_code == 403

            # Auditor can read reports & audit logs, cannot simulate
            assert (await client.get("/v1/report?patient_id=A-ONLY", headers={"Authorization": f"Bearer {tok_aud}"})).status_code == 200
            assert (await client.post("/v1/simulate", json={"x": -5.0, "y": -5.0, "z": -5.0, "patient_id": "A-ONLY"}, headers={"Authorization": f"Bearer {tok_aud}"})).status_code == 403
