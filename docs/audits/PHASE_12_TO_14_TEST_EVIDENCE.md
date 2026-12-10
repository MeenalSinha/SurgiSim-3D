# Phase 12 to 14 Test Evidence

All results below were directly executed and observed after the final edits.

## 1. Backend Scoped Suite & Per-Phase Counts
- `tests/test_all.py`: **46 passed in 0.54s**
- `tests/test_api.py`: **36 passed in 3.82s** (modernized cleanly to `/v1/` secured contracts; `TD-005` resolved)
- `tests/test_phase9_bridge_and_arbitration.py`: **20 passed in 0.85s**
- `tests/test_phase10_agents_and_config.py`: **10 passed in 0.55s**
- `tests/test_phase11_database_and_ownership.py`: **4 passed in 3.33s**
- `tests/test_phase12_security.py`: **5 passed in 3.68s**
- `tests/test_phase14_observability.py`: **3 passed in 2.87s**
- `tests/test_cross_phase_integration.py`: **1 passed in 3.76s**

## 2. Complete Backend Suite (Including Updated `test_api.py` & Optional `test_phase11_postgresql.py`)
- **Command:** `pytest -q` (without `SURGISIM_PG_TEST_URL`)
- **Result:** **125 passed, 1 skipped, 0 failed, 175 warnings in 8.96s** (exit code `0`).

## 3. Live PostgreSQL 17.9 Integration Test
- **Environment:** Ephemeral PostgreSQL `17.9` (`127.0.0.1:15433`), `SURGISIM_PG_TEST_URL=postgresql+asyncpg://postgres@127.0.0.1:15433/surgisim_test`.
- **Command:** `pytest tests/test_phase11_postgresql.py -v`
- **Result:** **1 passed in 1.65s** (exit code `0`; ran Alembic `0001_initial_schema` -> `0002_system_events` -> `0003_nullable_qnx_telemetry` upgrades including SQLite/PostgreSQL triggers).

## 4. Frontend Lint, Unit Tests, and Production Build
- **Lint (`npm run lint`):** `eslint src --ext .js,.jsx` -> **0 errors**.
- **Unit Tests (`npm run test`):** `vitest run` -> **Test Files 1 passed (1), Tests 11 passed (11)** in `src/tests/phase13_workstation.test.jsx` (`278ms` test execution; sandbox logged a non-fatal `EPERM` on parent `C:\Users\Meenal Sinha\Downloads\package.json`).
- **Build (`npm run build`):** `vite build` -> **PASS** (`684 modules transformed`, `dist/index.html 0.74 kB`, built in `7.99s`).

## 5. Native C / QNX CMake Debug & Release
- **Debug (`run_cmake_tests.bat`):** `4/4` portable host suites PASS (`test_foundation`, `test_protocol`, `test_safety_and_telemetry`, `test_gateway_bridge`), `test_qnx_ipc` `***Skipped` (non-QNX host; `0.36s`, exit code `0`).
- **Release (`run_cmake_tests.bat`):** `4/4` portable host suites PASS, `test_qnx_ipc` `***Skipped` (`0.30s`, exit code `0`).
- **Native QNX / QEMU:** **BLOCKED** (QNX SDP 8.0 and QEMU target image not installed on this Windows host).
