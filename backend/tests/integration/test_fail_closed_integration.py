"""Phase 15 Integration (Tier: Host + DB + QNX_TEST_DOUBLE): Fail-Closed Verification."""
from __future__ import annotations

import importlib
import pytest
from httpx import ASGITransport, AsyncClient

from core.config import reset_settings_cache
from qnx_bridge.protocol import MsgType
from tests.integration.conftest import QnxTestDoubleServer, TEST_HMAC_KEY, TEST_POLICY_SHA


@pytest.mark.asyncio
async def test_fail_closed_on_qnx_offline_and_deadline_miss(tmp_path, monkeypatch):
    # 1. Deadline miss from QNX supervisor -> FAIL_CLOSED even on safe coordinate
    def _late_handler(mtype: MsgType, req: dict):
        if mtype == MsgType.HEALTH_REQ:
            return QnxTestDoubleServer._default_response(mtype, req)
        return MsgType.SAFETY_DECISION, {
            "protocol_version": 1,
            "request_id": req["request_id"],
            "sequence_num": req["sequence_num"],
            "session_id": req["session_id"],
            "action_id": req["action_id"],
            "decision_status": "ALLOW",
            "applicable_rule_ids": [],
            "reason_codes": ["DEADLINE_EXCEEDED"],
            "policy_version": "1.0.0",
            "policy_sha256": TEST_POLICY_SHA,
            "processing_duration_ns": 25_000_000,
            "deadline_ns": 10_000_000,
            "deadline_met": False,
            "supervisor_health": "HEALTHY",
        }

    srv = QnxTestDoubleServer(handler=_late_handler)
    port = await srv.start()
    db_file = tmp_path / "p15_fc.db"

    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_file.as_posix()}")
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", "Phase15FailClosed!123")
    monkeypatch.setenv("QNX_BRIDGE_ENABLED", "true")
    monkeypatch.setenv("QNX_GATEWAY_HOST", "127.0.0.1")
    monkeypatch.setenv("QNX_GATEWAY_PORT", str(port))
    monkeypatch.setenv("QNX_IPC_HMAC_KEY", TEST_HMAC_KEY.decode("ascii"))
    monkeypatch.setenv("QNX_EXPECTED_POLICY_SHA256", TEST_POLICY_SHA)
    reset_settings_cache()

    import main as main_mod
    importlib.reload(main_mod)

    async with main_mod.lifespan(main_mod.app):
        transport = ASGITransport(app=main_mod.app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            tok = (
                await client.post("/v1/token", data={"username": "admin", "password": "Phase15FailClosed!123"})
            ).json()["access_token"]
            hdr = {"Authorization": f"Bearer {tok}"}

            r_late = await client.post("/v1/simulate", json={"x": -5.0, "y": -5.0, "z": -5.0}, headers=hdr)
            assert r_late.status_code == 200
            assert r_late.json()["compliance_status"] == "FAIL_CLOSED"
            assert r_late.json()["can_proceed"] is False

            # 2. Stop QNX double -> subsequent request fails closed
            await srv.stop()
            r_down = await client.post("/v1/simulate", json={"x": -5.0, "y": -5.0, "z": -5.0}, headers=hdr)
            assert r_down.status_code == 200
            assert r_down.json()["compliance_status"] == "FAIL_CLOSED"
            assert r_down.json()["can_proceed"] is False
