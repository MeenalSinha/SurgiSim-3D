"""
Isolated E2E Backend + QNX_TEST_DOUBLE launcher for Playwright Phase 15 browser tests.
Runs ONLY in disposable temp SQLite storage and never touches production data.
"""
from __future__ import annotations

import asyncio
import os
from pathlib import Path
import sys
import tempfile

_REPO_ROOT = Path(__file__).resolve().parents[2]
_BACKEND_DIR = _REPO_ROOT / "backend"
sys.path.insert(0, str(_BACKEND_DIR))

from tests.integration.conftest import QnxTestDoubleServer, TEST_HMAC_KEY, TEST_POLICY_SHA


async def _main() -> None:
    tmp_dir = Path(tempfile.mkdtemp(prefix="surgisim_e2e_"))
    db_file = tmp_dir / "e2e_test.db"

    qnx_srv = QnxTestDoubleServer()
    qnx_port = await qnx_srv.start()

    os.environ["APP_ENV"] = "test"
    os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{db_file.as_posix()}"
    os.environ["BOOTSTRAP_ADMIN_PASSWORD"] = "E2eAdminPassword!2026"
    os.environ["CORS_ORIGINS"] = "http://127.0.0.1:15174,http://localhost:15174"
    os.environ["QNX_BRIDGE_ENABLED"] = "true"
    os.environ["QNX_GATEWAY_HOST"] = "127.0.0.1"
    os.environ["QNX_GATEWAY_PORT"] = str(qnx_port)
    os.environ["QNX_IPC_HMAC_KEY"] = TEST_HMAC_KEY.decode("ascii")
    os.environ["QNX_EXPECTED_POLICY_VERSION"] = "1.0.0"
    os.environ["QNX_EXPECTED_POLICY_SHA256"] = TEST_POLICY_SHA
    os.environ["RATE_LIMIT_LOGIN_PER_MIN"] = "1000"
    os.environ["RATE_LIMIT_SIMULATE_PER_MIN"] = "1000"

    from core.config import reset_settings_cache
    reset_settings_cache()

    import main as main_mod
    from core.database import create_user
    from core.security import get_password_hash
    import uvicorn

    config = uvicorn.Config(main_mod.app, host="127.0.0.1", port=18123, log_level="warning")
    server = uvicorn.Server(config)

    # Seed secondary researcher user once lifespan initializes DB
    orig_startup = main_mod.app.router.on_startup

    async def _seed_extra_user() -> None:
        await asyncio.sleep(0.5)
        try:
            await create_user("researcher_b", get_password_hash("ResearcherBPass!2026"), role="researcher")
        except Exception:
            pass

    task = asyncio.create_task(_seed_extra_user())
    try:
        await server.serve()
    finally:
        task.cancel()
        await qnx_srv.stop()


if __name__ == "__main__":
    asyncio.run(_main())
