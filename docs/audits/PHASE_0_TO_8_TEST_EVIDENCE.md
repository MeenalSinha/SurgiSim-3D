# Phases 0–8 Test & Build Verification Evidence — SurgiSim-RT

**Project:** SurgiSim-RT  
**Date:** 2026-12-10  
**Policy:** Host compilation/unit tests, skipped native IPC host tests, blocked QNX/QEMU execution, backend baseline tests, and frontend builds are strictly separated and reported verbatim.

---

## 1. QNX C11 Subsystem — CMake + NMake + CTest (`MSVC 19.50.35728.0` / `14.50.35717`, `/std:c11 /W4 /WX`)

### 1.1 Debug Build & CTest (`CMAKE_BUILD_TYPE=Debug`, `/Ob0 /Od /RTC1 -MDd -Z7`)
- **Build Result:** `100% Built` — **0 warnings, 0 errors** (`surgisim_common`, `surgisim_ipc`, `test_foundation`, `test_protocol`, `test_safety_and_telemetry`, `test_qnx_ipc`).
- **CTest Result (`ctest --output-on-failure -V`):** `100% tests passed, 0 tests failed out of 4` (`0.93 sec` total):
  - `#1 test_foundation`: **Passed** (`0.30 sec`) — `test_foundation: ALL TESTS PASSED (5 suites).`
  - `#2 test_protocol`: **Passed** (`0.10 sec`) — `test_protocol: ALL TESTS PASSED (2 suites).`
  - `#3 test_safety_and_telemetry`: **Passed** (`0.13 sec`) — `test_safety_and_telemetry: ALL TESTS PASSED (6 suites).`
  - `#4 test_qnx_ipc`: **`***Skipped`** (`0.09 sec`) — exit code `77` (`SURGISIM_TEST_SKIP_CODE`), output: `test_qnx_ipc: SKIPPED (non-QNX host; honest NOT_READY stub verified).`

### 1.2 Release Build & CTest (`CMAKE_BUILD_TYPE=Release`, `/O2 /Ob2 /DNDEBUG -std:c11 -MD /W4 /WX`)
- Verified in generated `flags.make` that `/DNDEBUG` is active on all compiled translation units; `TEST_ASSERT` in [test_harness.h](../../qnx/tests/test_harness.h) remains active under `/DNDEBUG`.
- **Build Result:** `100% Built` — **0 warnings, 0 errors**.
- **CTest Result (`ctest --output-on-failure -V`):** `100% tests passed, 0 tests failed out of 4` (`0.76 sec` total):
  - `#1 test_foundation`: **Passed** (`0.16 sec`) — `test_foundation: ALL TESTS PASSED (5 suites).`
  - `#2 test_protocol`: **Passed** (`0.09 sec`) — `test_protocol: ALL TESTS PASSED (2 suites).`
  - `#3 test_safety_and_telemetry`: **Passed** (`0.11 sec`) — `test_safety_and_telemetry: ALL TESTS PASSED (6 suites).`
  - `#4 test_qnx_ipc`: **`***Skipped`** (`0.10 sec`) — exit code `77` (`test_qnx_ipc: SKIPPED (non-QNX host; honest NOT_READY stub verified).`)

### 1.3 Regression Tests Verified in Latest Run
- Strictly ascending `histogram_buckets_ns[]` and `allow_ipc_shutdown == false` validation (`test_foundation.c`).
- SemVer rejection (`"1.abc"` -> `SURGISIM_ERR_POLICY_INVALID`) (`test_foundation.c`).
- `SURGISIM_MSG_FAULT_INHIBIT` envelope & payload validation (`test_protocol.c`).
- Canonical SHA-256 invariance across reversed organ/zone/rule array ordering and minified whitespace (`test_canonical_sha256_order_invariance` in `test_safety_and_telemetry.c`).
- Histogram `sum_ns` `UINT64_MAX` saturation, ring overflow critical-loss tracking, deadline miss fail-closed blocking, monitor-unavailable fail-closed blocking, and cross-phase Tests A–H (`test_safety_and_telemetry.c`).

---

## 2. QNX Environment Check (`check_qnx_env.ps1`)
- **Command:** `powershell -ExecutionPolicy Bypass -File qnx\scripts\check_environment\check_qnx_env.ps1`
- **Result:** Exit code **`1`** (`ERROR: QNX 8.0 toolchain or QEMU is not configured.`). Reported `QNX_HOST`, `QNX_TARGET`, `QNX_CONFIGURATION`, `qcc`, `q++`, `make`, `mkqnximage`, `qemu-system-x86_64` all missing.

---

## 3. QNX Target (`qcc` / QEMU) Verification
- **QNX Cross-Compilation (`qcc`):** **BLOCKED** (QNX SDP 8.0 not installed).
- **QEMU Multi-Process Runtime (`qnx_supervisor`, `qnx_gateway`, `qnx_monitor`, `test_qnx_ipc`, `SIGEV_PULSE`, `SCHED_FIFO`, `SIGSTOP` fault injection):** **BLOCKED** (QNX SDP 8.0 & QEMU x86_64 not installed).

---

## 4. Phase 0 Baseline Regressions (Backend & Frontend)
- **Backend (`cd backend; python -m pytest tests/ -v`, Python `3.14.2`, pytest `8.2.0`):** **`10 failed, 36 passed, 36 skipped, 48 warnings in 0.77s`** (identical to Phase 0 baseline; `backend/requirements.txt` `pydantic==2.7.1` remains incompatible with `Python 3.14.2`, and Phase 0 test/agent defects belong to Phases 10–12).
- **Frontend (`cd frontend; npm run build`, Vite `v5.4.21`):** **PASSED** — `✓ 680 modules transformed`, `✓ built in 12.10s`, exit code **`0`** (`dist/index.html` `0.74 kB`, `dist/assets/index-CR7vdZTn.css` `21.40 kB`, `dist/assets/index-C4PBdJKY.js` `1,059.54 kB`, zero build errors).
