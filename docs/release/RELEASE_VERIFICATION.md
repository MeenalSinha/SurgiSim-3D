# Release Verification (`v2.2.0`)

**Verdict:** **HOST-VERIFIED RELEASE CANDIDATE — NATIVE QNX VALIDATION PENDING**

| Verification Check | Outcome |
|---|---|
| `docker compose config -q` | **PASS** |
| `docker compose up --build` (live daemon) | **BLOCKED** (Docker Desktop daemon not running) |
| Backend `pytest -q` + Integration | **132 passed, 1 skipped** |
| Live PostgreSQL 17.9 (`test_phase11_postgresql.py`) | **1 passed** |
| Fault Injection (`pytest tests/fault_injection/scenarios -v`) | **15 passed** |
| Frontend ESLint / Vitest / Vite Build | **0 errors / 11 passed / 693 modules built** |
| Playwright Chromium 160 E2E | **6 passed** |
| `npm audit --omit=dev` | **0 vulnerabilities** |
| `pip_audit -r backend/requirements.txt` | **3 advisories (`python-jose`/`ecdsa`, mitigated by `HS256`-only)** |
| C11 CMake/CTest (Debug & Release) | **4 passed, 1 skipped** (`test_qnx_ipc`) |
| Native QNX SDP 8.0 / QEMU (`qcc`, `mkqnximage`) | **BLOCKED** |
