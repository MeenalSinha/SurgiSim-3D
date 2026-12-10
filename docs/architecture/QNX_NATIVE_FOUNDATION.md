# QNX Native Application Foundation (Phase 3) — SurgiSim-RT

**Project:** SurgiSim-RT  
**Date:** 2026-12-10  
**Language Standard:** ISO C11 (`-Wall -Wextra -Werror` on `qcc`; `/W4 /WX` on MSVC host tests)

---

## 1. Native Project Structure (`qnx/`)
- `include/surgisim/`: `status/status_codes.h`, `common/{lifecycle.h,time_util.h}`, `logging/logger.h`, `config/{json_min.h,runtime_config.h,policy_config.h}`, `protocol/ipc_messages.h`, `ipc/qnx_ipc.h`.
- `src/`: Modular static libraries (`surgisim_common` host-portable; `surgisim_ipc` QNX-native).
- `apps/`: Three executable entry points (`qnx_supervisor`, `qnx_gateway`, `qnx_monitor`).
- `config/`: Example fixtures (`qnx_runtime.example.json`, `safety_policy.example.json`).
- `tests/`: Host-portable unit tests (`tests/unit/test_foundation.c`, `test_protocol.c`) and QNX IPC integration test (`tests/ipc/test_qnx_ipc.c`).

## 2. Configuration & Policy Preparation
- `surgisim_runtime_config_resolve_path()` resolves `--config <path>` or `SURGISIM_QNX_CONFIG`; returns `SURGISIM_ERR_CONFIG_MISSING` if absent (no silent fallbacks).
- `surgisim_runtime_config_load()` validates environment enum, non-empty service names, log level, message bounds (`64..65536`), IPC timeout (`1..60000 ms`), strict priority ordering (`monitor_priority > supervisor_priority > gateway_priority > 0`), deadline > 0, and watchdog interval > 0.
- `surgisim_policy_meta_load()` validates `policy_version` major version (`1.x`), `rule_count > 0`, and computes a deterministic 64-bit FNV-1a fingerprint (`fingerprint_hex`). Missing or invalid policies fail with `SURGISIM_ERR_POLICY_MISSING` / `SURGISIM_ERR_POLICY_INVALID`.

## 3. Dependency & License Management
- **Zero third-party C dependencies:** `json_min.c` is an in-repo, bounded, zero-heap-allocation C11 JSON key-lookup parser. No external libraries or unverified parsers were introduced.
