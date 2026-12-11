"""Scenario 3: Native IPC Failure — host portable NOT_READY verified; live QNX IPC skipped when unavailable."""
from __future__ import annotations

import subprocess
from pathlib import Path
import pytest
from framework.qnx_controller import is_qnx_target_available


def test_native_ipc_failure_honest_stub_or_qnx():
    if is_qnx_target_available():
        pytest.skip("QNX target detected — run native CTest test_qnx_ipc directly on QNX")
    exe = Path(
        r"C:\Users\Meenal Sinha\.gemini\antigravity\brain\e6cc4584-dc32-4b05-a59f-ffbda794ec23\scratch\cmake_dbg\test_qnx_ipc.exe"
    )
    if not exe.exists():
        pytest.skip("Host debug test_qnx_ipc.exe not built in scratch dir")
    proc = subprocess.run([str(exe)], capture_output=True, text=True, check=False)
    # test_qnx_ipc exits 77 (CTest SKIP) after verifying honest NOT_READY stub behavior
    assert proc.returncode == 77
    assert "NOT_READY" in proc.stdout
