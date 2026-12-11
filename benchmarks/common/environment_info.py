"""Environment metadata collector for Phase 17 benchmarks (no secrets or credentials)."""
from __future__ import annotations

import os
import platform
import shutil
import sys


def collect_environment_info() -> dict[str, object]:
    return {
        "os": platform.system(),
        "os_release": platform.release(),
        "os_version": platform.version(),
        "architecture": platform.machine(),
        "python_version": sys.version.split()[0],
        "cpu_count": os.cpu_count(),
        "qnx_qcc_available": shutil.which("qcc") is not None,
        "qemu_available": shutil.which("qemu-system-x86_64") is not None,
        "execution_tier": "host_windows_preliminary",
    }
