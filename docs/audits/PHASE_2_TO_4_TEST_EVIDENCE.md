# Phases 2–4 Test & Build Evidence — SurgiSim-RT

**Date:** 2026-12-10  
**Policy:** Host compilation/tests, QNX cross-compilation, QEMU execution, skipped tests, and blocked tests are strictly separated.

---

## 1. Host Compilation & Unit Tests (MSVC `19.50.35728.0`, `/std:c11 /W4 /WX`)

### 1.1 Debug Build (`/Od /DDEBUG`)
- **Command:** `cl.exe /nologo /std:c11 /W4 /WX /Od /DDEBUG ... test_foundation.c ... && test_foundation_dbg.exe`
- **Build Result:** **PASS** (0 warnings, 0 errors)
- **Test Output:** `test_foundation: ALL TESTS PASSED (5 suites).` (exit `0`)

### 1.2 Release Build (`/O2 /DNDEBUG` — Verifying `TEST_ASSERT` Active)
- **Command:** `cl.exe /nologo /std:c11 /W4 /WX /O2 /DNDEBUG ...`
- **`test_foundation_rel.exe`:** **PASS** — `test_foundation: ALL TESTS PASSED (5 suites).` (exit `0`)
- **`test_protocol_rel.exe`:** **PASS** — `test_protocol: ALL TESTS PASSED (2 suites).` (exit `0`)
- **`test_qnx_ipc_rel.exe`:** **SKIPPED** (exit `77`) — `test_qnx_ipc: SKIPPED (non-QNX host; honest NOT_READY stub verified).`

---

## 2. Environment Script Execution
- **Command:** `powershell -ExecutionPolicy Bypass -File qnx\scripts\check_environment\check_qnx_env.ps1`
- **Result:** Exited `1` as expected, reporting `QNX_HOST`, `QNX_TARGET`, `QNX_CONFIGURATION`, `qcc`, `q++`, `make`, `mkqnximage`, and `qemu-system-x86_64` missing.

---

## 3. QNX Cross-Compilation & QEMU Execution
- **`qcc` Build (`qnx/Makefile`, `qnx/examples/hello_qnx/Makefile`):** **BLOCKED** (QNX SDP 8.0 not installed).
- **QEMU x86_64 Boot & Multi-Process IPC (`qnx_supervisor`, `qnx_gateway`, `qnx_monitor`, `test_qnx_ipc`):** **BLOCKED** (QEMU and QNX Quick Start Target Image not installed).

---

## 4. Cross-Phase Regression Checks (Unchanged from Phase 0)
- **Backend (`python -m pytest tests/ -q`):** `10 failed, 36 passed, 36 skipped, 48 warnings in 0.61s` (0 regressions).
- **Frontend (`npm run build`):** `✓ 680 modules transformed`, `✓ built in 9.72s` (0 regressions).
