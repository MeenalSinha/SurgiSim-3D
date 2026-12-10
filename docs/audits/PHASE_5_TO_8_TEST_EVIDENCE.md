# Phases 5–8 Test Evidence — SurgiSim-RT

**Date:** 2026-12-10  
**Compiler:** MSVC `19.50.35728.0` (`/std:c11 /W4 /WX`, 0 warnings)

| Test Category | Debug (`/Od /DDEBUG`) | Release (`/O2 /DNDEBUG`, `TEST_ASSERT` active) | QNX Target (`qcc` / QEMU) |
|---|---|---|---|
| **Foundation (`test_foundation`)** | **PASS** (5 suites) | **PASS** (5 suites) | **BLOCKED** (QNX SDP 8.0 not installed) |
| **Protocol (`test_protocol`)** | **PASS** (2 suites) | **PASS** (2 suites) | **BLOCKED** |
| **SHA-256 (`test_sha256_nist_vectors`)** | **PASS** | **PASS** | **BLOCKED** |
| **Safety Engine (`test_safety_engine_and_deadlines`)** | **PASS** | **PASS** | **BLOCKED** |
| **Deadline (`test_safety_engine_and_deadlines` + `dt`)** | **PASS** | **PASS** | **BLOCKED** |
| **Watchdog (`test_watchdog_state_machine`)** | **PASS** | **PASS** | **BLOCKED** |
| **Telemetry (`test_telemetry_ring_and_hist`)** | **PASS** | **PASS** | **BLOCKED** |
| **Cross-Phase Integration (`Tests A–H`)** | **PASS** | **PASS** | **BLOCKED** |
| **Native IPC (`test_qnx_ipc`)** | — | **SKIPPED** (exit `77`, `SURGISIM_ERR_NOT_READY`) | **BLOCKED** |
