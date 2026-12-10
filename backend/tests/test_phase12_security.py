"""Phase 12 Security Tests: Bootstrap, JWT Hardening, RBAC, Ownership, Rate Limiting, Headers, Replay."""
from __future__ import annotations

from datetime import timedelta
import httpx
from jose import jwt
import pytest

from core.config import Settings, reset_settings_cache
from core.database import create_user
from core.security import create_access_token, decode_access_token, get_password_hash
from qnx_bridge.exceptions import QnxReplayError
from qnx_bridge.health import ReplayProtectionCache


class TestBootstrapAndJwt:
    @pytest.mark.asyncio
    async def test_no_default_admin_created_without_bootstrap_password(self, tmp_path, monkeypatch):
        db_file = tmp_path / "no_default_admin.db"
        monkeypatch.setenv("APP_ENV", "test")
        monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_file.as_posix()}")
        monkeypatch.setenv("QNX_BRIDGE_ENABLED", "false")
        monkeypatch.delenv("BOOTSTRAP_ADMIN_PASSWORD", raising=False)
        reset_settings_cache()

        import main as main_mod
        from core.database import get_user

        async with main_mod.lifespan(main_mod.app):
            assert await get_user("admin") is None

    def test_jwt_hardening_rejects_expired_wrong_alg_and_bad_claims(self, monkeypatch):
        monkeypatch.setenv("APP_ENV", "test")
        monkeypatch.setenv("JWT_SECRET", "s" * 40)
        reset_settings_cache()

        tok = create_access_token({"sub": "alice", "role": "researcher"})
        decoded = decode_access_token(tok)
        assert decoded is not None and decoded["sub"] == "alice"

        expired = create_access_token({"sub": "alice", "role": "researcher"}, expires_delta=timedelta(seconds=-5))
        assert decode_access_token(expired) is None

        # Wrong issuer
        bad_iss = jwt.encode(
            {"sub": "alice", "iss": "evil", "aud": "surgisim-rt-api", "iat": 1, "nbf": 1, "exp": 9999999999},
            "s" * 40,
            algorithm="HS256",
        )
        assert decode_access_token(bad_iss) is None

        # Alg none attack rejected
        import base64, json
        h_b64 = base64.urlsafe_b64encode(json.dumps({"alg": "none", "typ": "JWT"}).encode()).rstrip(b"=").decode()
        p_b64 = base64.urlsafe_b64encode(json.dumps({"sub": "alice"}).encode()).rstrip(b"=").decode()
        none_tok = f"{h_b64}.{p_b64}."
        assert decode_access_token(none_tok) is None

    def test_persistent_replay_cache_blocks_post_restart_sequence(self):
        cache = ReplayProtectionCache(max_capacity=100)
        cache.seed_session_sequence("SESS-R", 5)
        with pytest.raises(QnxReplayError):
            cache.register_outbound("REQ-OLD", "SESS-R", 5)
        cache.register_outbound("REQ-NEW", "SESS-R", 6)


@pytest.mark.asyncio
async def test_rbac_deactivation_rate_limit_and_security_headers(tmp_path, monkeypatch):
    db_file = tmp_path / "phase12.db"
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_file.as_posix()}")
    monkeypatch.setenv("QNX_BRIDGE_ENABLED", "false")
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", "AdminStrongPwd123!")
    monkeypatch.setenv("JWT_SECRET", "j" * 40)
    reset_settings_cache()

    import main as main_mod

    async with main_mod.lifespan(main_mod.app):
        await create_user("res1", get_password_hash("ResearchPass123!"), "Researcher One", "researcher")
        await create_user("aud1", get_password_hash("AuditorPass1234!"), "Auditor One", "auditor")

        transport = httpx.ASGITransport(app=main_mod.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            adm_tok = (await client.post("/v1/token", data={"username": "admin", "password": "AdminStrongPwd123!"})).json()["access_token"]
            res_tok = (await client.post("/v1/token", data={"username": "res1", "password": "ResearchPass123!"})).json()["access_token"]
            aud_tok = (await client.post("/v1/token", data={"username": "aud1", "password": "AuditorPass1234!"})).json()["access_token"]

            adm_hdr = {"Authorization": f"Bearer {adm_tok}"}
            res_hdr = {"Authorization": f"Bearer {res_tok}"}
            aud_hdr = {"Authorization": f"Bearer {aud_tok}"}

            # Security headers present
            me_res = await client.get("/v1/auth/me", headers=res_hdr)
            assert me_res.status_code == 200
            assert me_res.headers.get("X-Content-Type-Options") == "nosniff"
            assert me_res.headers.get("X-Frame-Options") == "DENY"
            assert me_res.json()["role"] == "researcher"

            # Researcher cannot access admin or system diagnostics
            assert (await client.get("/v1/admin/users", headers=res_hdr)).status_code == 403
            assert (await client.get("/v1/system-events", headers=res_hdr)).status_code == 403

            # Auditor can inspect system-events & sessions read, but CANNOT simulate or create sessions
            assert (await client.get("/v1/system-events", headers=aud_hdr)).status_code == 200
            assert (await client.post("/v1/simulate", json={"x": -5.0, "y": -5.0, "z": -5.0}, headers=aud_hdr)).status_code == 403
            assert (await client.post("/v1/sessions", json={"session_id": "S-AUD", "organ": "liver"}, headers=aud_hdr)).status_code == 403

            # Admin can deactivate user and deactivated user token is rejected
            r_deact = await client.patch("/v1/admin/users/res1/status", json={"is_active": False}, headers=adm_hdr)
            assert r_deact.status_code == 200
            assert (await client.get("/v1/auth/me", headers=res_hdr)).status_code == 401

            # Login brute-force rate limit triggers 429 + Retry-After
            got_429 = False
            for _ in range(25):
                r_fail = await client.post("/v1/token", data={"username": "admin", "password": "wrong"})
                if r_fail.status_code == 429:
                    assert "retry-after" in r_fail.headers
                    got_429 = True
                    break
            assert got_429 is True


@pytest.mark.asyncio
async def test_last_admin_protection_and_bounded_rate_limiter(tmp_path, monkeypatch):
    from middleware.rate_limit import RateLimitMiddleware
    from core.config import Settings

    # Unsupported JWT algorithm rejected at config validation
    with pytest.raises(Exception):
        Settings(jwt_algorithm="RS256")

    # Bounded rate limiter evicts old buckets cleanly
    rl = RateLimitMiddleware(app=lambda s, r, se: None, max_buckets=20, trust_proxy_headers=False)
    for i in range(50):
        scope = {"type": "http", "path": "/v1/token", "client": (f"10.0.0.{i}", 12345), "headers": [(b"x-forwarded-for", b"1.2.3.4")]}
        assert rl._get_ip(scope) == f"10.0.0.{i}"
        rl._evict_if_needed(0.0)
        rl._buckets[f"/v1/token:10.0.0.{i}"] = type("B", (), {"count": 1, "window_start": 0.0})()
    assert rl.bucket_count() <= 20

    from httpx import ASGITransport, AsyncClient
    import importlib

    db_file = tmp_path / "p12_admin_guard.db"
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("QNX_BRIDGE_ENABLED", "false")
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", "StrongAdminPassword!123")
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_file.as_posix()}")
    reset_settings_cache()

    import main as main_mod
    importlib.reload(main_mod)
    app = main_mod.app
    async with main_mod.lifespan(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            adm_tok = (
                await client.post("/v1/token", data={"username": "admin", "password": "StrongAdminPassword!123"})
            ).json()["access_token"]
            adm_hdr = {"Authorization": f"Bearer {adm_tok}"}

            # Admin cannot deactivate themselves or the last active admin
            r_self = await client.patch("/v1/admin/users/admin/status", json={"is_active": False}, headers=adm_hdr)
            assert r_self.status_code == 409

            # Security headers present; HSTS absent in development HTTP mode
            r_root = await client.get("/")
            assert r_root.headers.get("content-security-policy") == "default-src 'self'; frame-ancestors 'none'"
            assert "strict-transport-security" not in r_root.headers
