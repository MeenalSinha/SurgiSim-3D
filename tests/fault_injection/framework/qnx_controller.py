"""QNX target availability detector for Phase 16 (honestly classifies native QNX gates)."""
from __future__ import annotations

import shutil


def is_qnx_target_available() -> bool:
    return shutil.which("qcc") is not None and shutil.which("qemu-system-x86_64") is not None
