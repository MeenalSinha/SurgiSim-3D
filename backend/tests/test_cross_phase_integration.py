"""Cross-Phase Integration Tests (Phases 9-11): FastAPI + 7 Agents + QNX Bridge + Arbitrator + SQLAlchemy DB."""
from __future__ import annotations

import asyncio
import pytest
import httpx

from core.config import reset_settings_cache
from core.database import create_user
from core.security import get_password_hash
from qnx_bridge.framing import encode_frame, read_frame
from qnx_bridge.protocol import MsgType

TEST_HMAC = "0123456789abcdef0123456789abcdef"
TEST_SHA = "b" * 64


async def _start_qnx_test_server(mode_ref: dict):
    async def handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        try:
            while True:
                try:
                    mtype, payload = await read_frame(reader, TEST_HMAC.encode("utf-8"), 16384)
                except Exception:
                    break
                if mtype == MsgType.HEALTH_REQ:
                    resp = encode_frame(
                        MsgType.HEALTH_RESP,
                        {
                            "protocol_version": 1,
                            "request_id": payload["request_id"],
                            "supervisor_health": "HEALTHY",
                            "policy_version": "1.0.0",
                            "policy_sha256": TEST_SHA,
                        },
                        TEST_HMAC.encode("utf-8"),
                        16384,
                    )
                    writer.write(resp)
                    await writer.drain()
                elif mtype == MsgType.ACTION_PROPOSAL:
                    m = mode_ref["mode"]
                    if m == "delay":
                        await asyncio.sleep(0.35)
                        break
                    dec_status = "BLOCK" if m == "block" else ("FLAG" if m == "flag" else "ALLOW")
                    dec = {
                        "protocol_version": 1,
                        "request_id": payload["request_id"],
                        "sequence_num": payload["sequence_num"],
                        "decision_status": dec_status,
                        "applicable_rule_ids": ["QNX-TEST-1"],
                        "reason_codes": [m.upper()],
                        "processing_duration_ns": 25000,
                        "deadline_ns": 5000000,
                        "deadline_met": m != "deadline_miss",
                        "supervisor_health": "HEALTHY",
                        "policy_version": "1.0.0",
                        "policy_sha256": "c" * 64 if m == "policy_mismatch" else TEST_SHA,
                    }
                    raw = bytearray(
                        encode_frame(MsgType.SAFETY_DECISION, dec, TEST_HMAC.encode("utf-8"), 16384)
                    )
                    if m == "bad_hmac":
                        raw[-2] ^= 0xFF
                    writer.write(bytes(raw))
                    await writer.drain()
        finally:
            writer.close()

    server = await asyncio.start_server(handle, "127.0.0.1", 0)
    return server, server.sockets[0].getsockname()[1]


@pytest.mark.asyncio
async def test_end_to_end_fastapi_qnx_arbitration_and_ownership(tmp_path, monkeypatch):
    mode_ref = {"mode": "allow"}
    server, port = await _start_qnx_test_server(mode_ref)

    db_file = tmp_path / "e2e.db"
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_file.as_posix()}")
    monkeypatch.setenv("QNX_BRIDGE_ENABLED", "true")
    monkeypatch.setenv("QNX_GATEWAY_HOST", "127.0.0.1")
    monkeypatch.setenv("QNX_GATEWAY_PORT", str(port))
    monkeypatch.setenv("QNX_REQUEST_TIMEOUT_MS", "150")
    monkeypatch.setenv("QNX_IPC_HMAC_KEY", TEST_HMAC)
    monkeypatch.setenv("QNX_EXPECTED_POLICY_SHA256", TEST_SHA)
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", "AdminSecurePass123!")
    reset_settings_cache()

    import main as main_mod

    async with main_mod.lifespan(main_mod.app):
        # Create secondary user for cross-user ownership checks
        await create_user("bob", get_password_hash("bob_secret_123"), "Bob Researcher", "researcher")

        transport = httpx.ASGITransport(app=main_mod.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            # Unauthenticated /v1/simulate rejected
            r_unauth = await client.post("/v1/simulate", json={"x": -5.0, "y": -5.0, "z": -5.0})
            assert r_unauth.status_code == 401

            # Login as admin
            r_tok = await client.post("/v1/token", data={"username": "admin", "password": "AdminSecurePass123!"})
            assert r_tok.status_code == 200
            admin_hdr = {"Authorization": f"Bearer {r_tok.json()['access_token']}"}

            # Login as bob
            r_bob = await client.post("/v1/token", data={"username": "bob", "password": "bob_secret_123"})
            assert r_bob.status_code == 200
            bob_hdr = {"Authorization": f"Bearer {r_bob.json()['access_token']}"}

            # 1. Valid safe action + QNX ALLOW -> APPROVED
            r_ok = await client.post("/v1/simulate", json={"x": -5.0, "y": -5.0, "z": -5.0}, headers=admin_hdr)
            assert r_ok.status_code == 200
            d_ok = r_ok.json()
            assert d_ok["compliance_status"] == "APPROVED"
            assert d_ok["can_proceed"] is True

            # 2. Safe analytical action + QNX BLOCK -> BLOCKED (QNX wins)
            mode_ref["mode"] = "block"
            r_blk = await client.post("/v1/simulate", json={"x": -5.0, "y": -5.0, "z": -5.0}, headers=admin_hdr)
            assert r_blk.status_code == 200
            assert r_blk.json()["compliance_status"] == "BLOCKED"
            assert r_blk.json()["can_proceed"] is False

            # 3. Analytical BLOCK + QNX ALLOW -> BLOCKED
            mode_ref["mode"] = "allow"
            r_an_blk = await client.post("/v1/simulate", json={"x": 0.1, "y": 0.2, "z": 0.0}, headers=admin_hdr)
            assert r_an_blk.status_code == 200
            assert r_an_blk.json()["compliance_status"] == "BLOCKED"
            assert r_an_blk.json()["can_proceed"] is False

            # 4. Tampered HMAC -> FAIL_CLOSED
            mode_ref["mode"] = "bad_hmac"
            r_hmac = await client.post("/v1/simulate", json={"x": -5.0, "y": -5.0, "z": -5.0}, headers=admin_hdr)
            assert r_hmac.status_code == 200
            assert r_hmac.json()["compliance_status"] == "FAIL_CLOSED"
            assert r_hmac.json()["can_proceed"] is False

            # 5. Policy SHA mismatch -> FAIL_CLOSED
            mode_ref["mode"] = "policy_mismatch"
            r_pol = await client.post("/v1/simulate", json={"x": -5.0, "y": -5.0, "z": -5.0}, headers=admin_hdr)
            assert r_pol.status_code == 200
            assert r_pol.json()["compliance_status"] == "FAIL_CLOSED"
            assert r_pol.json()["can_proceed"] is False

            # 6. Deadline exceeded -> FAIL_CLOSED
            mode_ref["mode"] = "deadline_miss"
            r_dl = await client.post("/v1/simulate", json={"x": -5.0, "y": -5.0, "z": -5.0}, headers=admin_hdr)
            assert r_dl.status_code == 200
            assert r_dl.json()["compliance_status"] == "FAIL_CLOSED"
            assert r_dl.json()["can_proceed"] is False

            # 7. Cross-user access to admin's DEMO session rejected (403)
            r_cross = await client.get("/v1/audit-log?patient_id=DEMO", headers=bob_hdr)
            assert r_cross.status_code == 403
            r_cross_sim = await client.post("/v1/simulate", json={"x": -5.0, "y": -5.0, "z": -5.0, "patient_id": "DEMO"}, headers=bob_hdr)
            assert r_cross_sim.status_code == 403

            # 8. QNX server stopped -> FAIL_CLOSED
            await main_mod.app.state.qnx_bridge.close()
            server.close()
            if hasattr(server, "close_clients"):
                server.close_clients()
            await server.wait_closed()
            r_down = await client.post("/v1/simulate", json={"x": -5.0, "y": -5.0, "z": -5.0}, headers=admin_hdr)
            assert r_down.status_code == 200
            assert r_down.json()["compliance_status"] == "FAIL_CLOSED"
            assert r_down.json()["can_proceed"] is False
            assert r_down.json()["arbitration"]["fail_closed_triggered"] is True
