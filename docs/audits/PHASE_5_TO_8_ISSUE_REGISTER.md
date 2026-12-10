# Phases 5–8 Issue Register — SurgiSim-RT

**Date:** 2026-12-10

| ID | Severity | Component | Finding | Root Cause | Fix | Verification | Status |
|---|---|---|---|---|---|---|---|
| **P58-001** | **MEDIUM** | `qnx/include/surgisim/config/policy_config.h` | `"units": "normalized_units"` (16 chars) failed `parse_str_at()` bounds check (`char units[16]`). | Buffer size did not account for NUL terminator (`16 + 1 = 17` bytes). | Widened `units` to `char units[32]`. | `test_foundation_dbg` & `test_foundation_rel` passed. | **FIXED AND VERIFIED** |
| **P58-002** | **HIGH** | QNX SDP 8.0 / QEMU Environment | `qcc`, `q++`, `mkqnximage`, `qemu-system-x86_64` not installed on Windows host. | Requires manual QNX Software Center license/auth & Ubuntu 24.04 WSL2. | Documented manual steps in `docs/environment/QNX_SETUP_GUIDE.md`; kept host stubs honest (`SURGISIM_ERR_NOT_READY`). | `check_qnx_env.ps1` exited `1`. | **BLOCKED** |
| **P58-003** | **MEDIUM** | `qnx/apps/qnx_supervisor/main.c` | `consecutive_miss_threshold` (`3U`) and default histogram buckets (`default_buckets[5]`) are initialized in `main.c` rather than `qnx_runtime.example.json`. | Phase 8 focused on core telemetry structures; runtime JSON extension for histogram/deadline threshold deferred. | Tracked for Phase 9/10 config harmonization. | Code audit. | **OPEN** |
| **P58-004** | **LOW** | `qnx/apps/qnx_supervisor/main.c` | `SHUTDOWN_REQUEST` & `FAULT` reset authorization over local IPC. | Local IPC auth (`_msg_info` `pid`/`uid` check) scheduled for Phase 12. | Documented in `THREAT_MODEL.md` & `PHASE_2_TO_4_ISSUE_REGISTER.md`. | Code audit. | **ACCEPTED LIMITATION (Phase 12)** |
