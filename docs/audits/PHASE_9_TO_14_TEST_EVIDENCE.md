# Phase 9 to 14 Consolidated Test Evidence

**Environment:** Windows 11 (x64), Python `3.14.2`, Node.js `v22.19.0`, PostgreSQL `17.9` (ephemeral local instance), QNX SDP 8.0 / QEMU (`UNAVAILABLE / BLOCKED`).  
All tests below were executed after the final code modifications.

## 1. Per-Phase & Complete Backend Suite (SQLite Async)
Exact command sequence (`backend/`):
- `pytest tests/test_all.py -q` -> **46 passed, 80 warnings in 0.54s** (`0` failed, `0` skipped)
- `pytest tests/test_api.py -q` -> **36 passed, 51 warnings in 3.82s** (`0` failed, `0` skipped)
- `pytest tests/test_phase9_bridge_and_arbitration.py -q` -> **20 passed in 0.85s** (`0` failed, `0` skipped)
- `pytest tests/test_phase10_agents_and_config.py -q` -> **10 passed, 5 warnings in 0.55s** (`0` failed, `0` skipped)
- `pytest tests/test_phase11_database_and_ownership.py -q` -> **4 passed in 3.33s** (`0` failed, `0` skipped)
- `pytest tests/test_phase12_security.py -q` -> **5 passed, 6 warnings in 3.68s** (`0` failed, `0` skipped)
- `pytest tests/test_phase14_observability.py -q` -> **3 passed, 16 warnings in 2.87s** (`0` failed, `0` skipped)
- `pytest tests/test_cross_phase_integration.py -q` -> **1 passed, 17 warnings in 3.76s** (`0` failed, `0` skipped)
- **Full Backend Suite (`pytest -q`, without `SURGISIM_PG_TEST_URL`):** **125 passed, 1 skipped (`tests/test_phase11_postgresql.py`), 0 failed, 175 warnings in 8.96s** (exit code `0`).

## 2. Live PostgreSQL 17.9 Suite
- **Command:** `SURGISIM_PG_TEST_URL="postgresql+asyncpg://postgres@127.0.0.1:15433/surgisim_test" pytest tests/test_phase11_postgresql.py -v`
- **Result:** **1 passed in 1.65s** (exit code `0`; executed Alembic migrations `0001_initial_schema` -> `0002_system_events` -> `0003_nullable_qnx_telemetry`, PostgreSQL `audit_events` + `system_events` immutability triggers, ownership, and concurrent transactions).

## 3. Frontend Verification (`frontend/`)
- **ESLint (`npm run lint`):** `eslint src --ext .js,.jsx` -> **0 errors** (exit code `0`).
- **Vitest (`npm run test`):** `vitest run` (`src/tests/phase13_workstation.test.jsx`) -> **Test Files 1 passed (1), Tests 11 passed (11)** (`278ms` test duration; sandbox logged non-fatal `EPERM` reading parent `C:\Users\Meenal Sinha\Downloads\package.json`).
- **Production Build (`npm run build`):** `vite build` -> **PASS** (`684 modules transformed`, `dist/index.html 0.74 kB`, built in `7.99s`).

## 4. Native C / QNX CMake Debug & Release
- **Debug (`run_cmake_tests.bat`):** **4 passed** (`test_foundation`, `test_protocol`, `test_safety_and_telemetry`, `test_gateway_bridge`), **1 skipped** (`test_qnx_ipc`), `0` failed (`0.36s`).
- **Release (`run_cmake_tests.bat`):** **4 passed**, **1 skipped** (`test_qnx_ipc`), `0` failed (`0.30s`).
- **Native QNX `qcc` / QEMU Runtime:** **BLOCKED** (`qcc` and `qemu-system-x86_64` not installed).
