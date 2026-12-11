"""Isolated subprocess lifecycle controller for Phase 16 crash/restart fault tests."""
from __future__ import annotations

import subprocess
import sys
from typing import Optional


class ProcessController:
    def __init__(self) -> None:
        self._proc: Optional[subprocess.Popen] = None

    def start_python(self, args: list[str], env: dict[str, str] | None = None) -> subprocess.Popen:
        self._proc = subprocess.Popen(
            [sys.executable, *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
        )
        return self._proc

    def terminate(self) -> Optional[int]:
        if self._proc is None:
            return None
        if self._proc.poll() is None:
            self._proc.kill()
            self._proc.wait(timeout=5)
        rc = self._proc.returncode
        self._proc = None
        return rc
