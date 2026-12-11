"""Pytest configuration for Phase 16 fault-injection suite."""
from __future__ import annotations

from pathlib import Path
import sys

_FI_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _FI_DIR.parent.parent
_BACKEND_DIR = _REPO_ROOT / "backend"
for p in (str(_FI_DIR), str(_BACKEND_DIR), str(_REPO_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)
