# Phases 2–4 Configuration Re-Audit — SurgiSim-RT

**Date:** 2026-12-10  
**Scope:** `qnx/include/`, `qnx/src/`, `qnx/apps/`, `qnx/config/`, `qnx/scripts/`, `qnx/Makefile`, `qnx/CMakeLists.txt`, `qnx/toolchains/`.

| Item | Location | Classification | Status |
|---|---|---|---|
| `SURGISIM_IPC_MAGIC` (`0x53525431U`), `SURGISIM_IPC_PROTO_VERSION` (`1U`) | `qnx/include/surgisim/protocol/ipc_messages.h` | Legitimate centralized protocol invariant | **OK** |
| `SURGISIM_ENV_CONFIG_PATH` (`"SURGISIM_QNX_CONFIG"`) | `qnx/include/surgisim/config/runtime_config.h` | Env var lookup key | **OK** |
| Operational settings (priorities, timeouts, service names, deadline, watchdog interval, policy path, log level, max bytes) | `qnx/src/config/runtime_config.c` | Externalized to JSON config (`--config` or `SURGISIM_QNX_CONFIG`), validated at startup | **OK** |
| `qnx/config/qnx_runtime.example.json`, `safety_policy.example.json` | `qnx/config/` | Explicitly named `.example.json` fixtures; never loaded implicitly by production code | **OK** |
| `TARGET_ARCH ?= gcc_ntox86_64`, `BUILD_TYPE ?= release` | `qnx/Makefile` | Overridable build parameters; no SDK path hardcoded | **OK** |
| Secrets / Passwords / License Credentials | Entire `qnx/` tree | None present | **OK** |
