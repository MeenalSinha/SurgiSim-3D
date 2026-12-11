# Phases 18–20 Test Evidence

| Verification Gate | Command / Scope | Result |
|---|---|---|
| Backend Full Suite | `pytest -q` (in `backend/`) | **132 passed, 1 skipped** (`10.75s`) |
| Live PostgreSQL 17.9 | `pytest tests/test_phase11_postgresql.py -v` | **1 passed** (`3.03s`) |
| Fault Injection (Phase 16) | `pytest tests/fault_injection/scenarios -v` | **15 passed** (`3.19s`) |
| Frontend ESLint / Vitest / Build | `npm run lint && npm run test && npm run build` | **0 errors / 11 passed / 693 modules built** |
| Playwright Chromium 160 E2E | `npx playwright test --reporter=list` | **6 passed** (`8.3s`) |
| C11 CMake/CTest (Debug & Release) | `MSVC 19.50` `/W4 /WX` | **4 passed, 1 skipped** (`test_qnx_ipc`) |
| `npm audit --omit=dev` | Production frontend deps | **0 vulnerabilities** |
| `pip_audit -r backend/requirements.txt` | Backend deps | **3 advisories** (`python-jose`/`ecdsa`, unreachable under `HS256`-only) |
| `docker compose config -q` | Compose schema validation | **PASS** |
| Live Docker Compose / QNX QEMU | Runtime target | **BLOCKED** (Docker daemon offline / QNX SDP 8.0 absent) |
