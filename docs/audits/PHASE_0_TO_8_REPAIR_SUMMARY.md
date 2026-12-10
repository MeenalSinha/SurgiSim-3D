# Phases 0–8 Repair Summary — SurgiSim-RT

**Project:** SurgiSim-RT  
**Date:** 2026-12-10

---

## Summary of Implemented Code, Build, Protocol & Documentation Repairs

Across the Phases 0–8 auditing and debugging cycles, all host-verifiable software, build, protocol, safety, configuration, and documentation defects were resolved without breaking existing `backend/` or `frontend/` Phase 0 baselines:

1. **CMake & MSVC Build Reliability (`P08-005`):**
   - Configured `CMP0141` `Embedded` (`/Z7`) and `/Zi -> /Z7` replacement in [qnx/CMakeLists.txt](../../qnx/CMakeLists.txt) to eliminate `mspdbsrv.exe` named-pipe failures (`C1902`).
   - Added `WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/..` to every `add_test()` entry so out-of-tree `ctest` invocations resolve `qnx/config/*.json`.
   - Retained `SKIP_RETURN_CODE 77` on `test_qnx_ipc` and active `TEST_ASSERT` checks under Release `/DNDEBUG` (`qnx/tests/test_harness.h`).
2. **Parser & Policy Integrity (`ISS-003`, `P58-001`, `P58-006`, `P08-001`, `P08-002`):**
   - Replaced substring lookups with a recursive-descent validator and capped `SURGISIM_JSON_MAX_DEPTH` to `8U` (~32 KB max stack for QNX RT threads) in [json_min.c](../../qnx/src/config/json_min.c).
   - Fixed `skip_json_bracketed()` escaped-quote parity (`(bs % 2) == 0`), enforced strict SemVer `MAJOR.MINOR.PATCH` digit checking, fixed `compute_canonical_sha256()` `snprintf` truncation check (`n >= (int)sizeof(line)`), sorted `organs[]`, `zones[]`, and `rules[]` deterministically before SHA-256 hashing in [policy_config.c](../../qnx/src/config/policy_config.c), and widened `units[32]` in [policy_config.h](../../qnx/include/surgisim/config/policy_config.h).
3. **IPC Protocol & Watchdog/Supervisor Integration (`ISS-005`, `ISS-010`, `P58-003`, `P58-004`, `P58-005`, `P08-003`, `P08-004`):**
   - Externalized watchdog thresholds, ring capacity, ascending histogram buckets, and `allow_ipc_shutdown` (`false` in example config) in [runtime_config.c](../../qnx/src/config/runtime_config.c) and [qnx_runtime.example.json](../../qnx/config/qnx_runtime.example.json).
   - Enforced `monitor_supervision_required` fail-closed blocking in [safety_engine.c](../../qnx/src/supervisor/safety_engine.c).
   - Added `SURGISIM_MSG_FAULT_INHIBIT` (`17`) in [ipc_messages.h](../../qnx/include/surgisim/protocol/ipc_messages.h) and [ipc_validation.c](../../qnx/src/protocol/ipc_validation.c), handled it in [qnx_supervisor/main.c](../../qnx/apps/qnx_supervisor/main.c) alongside `allow_ipc_shutdown` enforcement and non-skewing inhibit metric accounting, and transmitted it on watchdog faults in [qnx_monitor/main.c](../../qnx/apps/qnx_monitor/main.c).
   - Added saturating `uint64_t` addition in [telemetry.c](../../qnx/src/telemetry/telemetry.c).
4. **Documentation Consistency (`P08-006`, `P08-007`):**
   - Reconciled [IMPLEMENTATION_ROADMAP.md](../roadmap/IMPLEMENTATION_ROADMAP.md), [QNX_ENVIRONMENT_REPORT.md](../environment/QNX_ENVIRONMENT_REPORT.md), [CONFIGURATION_SPECIFICATION.md](../operations/CONFIGURATION_SPECIFICATION.md), and [PHASE_5_TO_8_ISSUE_REGISTER.md](PHASE_5_TO_8_ISSUE_REGISTER.md), and consolidated complete evidence under `PHASE_0_TO_8_*.md`.
