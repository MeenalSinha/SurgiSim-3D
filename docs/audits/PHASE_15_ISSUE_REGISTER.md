# Phase 15 Issue Register

| ID | Component | Symptom | Root Cause | Resolution | Status |
|---|---|---|---|---|---|
| P15-001 | `backend/agents/{input,anatomy}_agent.py` | `KeyError: 'base_risk_multiplier'` outside `backend/` CWD | Relative `"data/..."` path resolution | Resolved via `Path(__file__).resolve().parent.parent / "data"` + settings injection | **FIXED AND VERIFIED** |
| P15-002 | `backend/db/engine.py` | `SQLITE_BUSY` read-to-write upgrade deadlock | Concurrent SQLite coroutines sharing file lock | Added per-loop `asyncio.Lock` (`WeakKeyDictionary`) in `DatabaseManager.session()` | **FIXED AND VERIFIED** |
| P15-003 | `frontend/vitest.config.js` | `vitest run` executed Playwright `e2e/*.spec.js` | Missing `e2e/**` exclusion | Added `exclude: ['**/node_modules/**', '**/dist/**', 'e2e/**']` | **FIXED AND VERIFIED** |
| P15-004 | Host QNX Toolchain | `qcc`, `mkqnximage`, `qemu-system-x86_64` missing | QNX SDP 8.0 not installed on Windows 11 host | Marked native QNX/QEMU execution **BLOCKED** | **BLOCKED** |
