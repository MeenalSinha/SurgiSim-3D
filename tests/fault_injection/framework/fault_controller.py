"""Safety-guarded fault-injection coordinator for Phase 16 isolated testing."""
from __future__ import annotations

import os
from pathlib import Path


class UnsafeFaultTargetError(RuntimeError):
    """Raised if fault injection is attempted outside an isolated test environment."""


def assert_isolated_test_environment(db_path: Path | None = None, host: str = "127.0.0.1") -> None:
    app_env = os.environ.get("APP_ENV", "test").lower()
    if app_env in {"production", "staging"}:
        raise UnsafeFaultTargetError(f"Fault injection refused in APP_ENV={app_env}")
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise UnsafeFaultTargetError(f"Fault injection refused for non-loopback host {host}")
    if db_path is not None and "surgisim_rt.db" == db_path.name:
        raise UnsafeFaultTargetError("Fault injection refused against primary database file")
