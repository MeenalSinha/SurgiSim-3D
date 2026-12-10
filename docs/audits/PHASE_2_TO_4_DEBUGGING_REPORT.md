# Phases 2–4 Comprehensive Debugging & Audit Report — SurgiSim-RT

**Date:** 2026-12-10  
**Scope:** End-to-end debugging, code review, security review, configuration re-audit, and host/QNX verification of Phases 2, 3, and 4.

---

## 1. Executive Summary
An in-depth implementation audit of Phases 2–4 uncovered **11 concrete defects** across build automation, test integrity, JSON parsing, configuration path resolution, signal handling, time conversion, logging escaping, IPC pulse/handshake validation, and error-return checking. All **11 defects** were reproduced or statically confirmed, fixed at the root cause, covered by regression tests, and verified in both Debug (`/DDEBUG`) and Release (`/DNDEBUG`) builds with `/W4 /WX` (zero warnings).

QNX SDP 8.0 (`qcc`, `q++`, `mkqnximage`) and QEMU (`qemu-system-x86_64`) remain **NOT INSTALLED** on this Windows host, so `qcc` cross-compilation and QEMU multi-process IPC execution remain **BLOCKED** and are never misrepresented as passed.

## 2. Initial Repository Status & Phase Findings

### Phase 2 Findings
- `qnx/examples/hello_qnx/Makefile` and `qnx/Makefile` used `CC ?= qcc`. In GNU Make, `CC` has `origin(CC) == "default"` (`cc`), so `CC ?= qcc` silently kept the host `cc` compiler instead of `qcc`.
- `qnx/scripts/check_environment/check_qnx_env.ps1` / `.sh` checked only non-empty env vars, not directory existence (`-d` / `Test-Path`).
- `qnx/scripts/qemu/stop_qemu.sh` exited `0` even when no QEMU process was stopped.

### Phase 3 Findings
- **Test Integrity Defect:** `qnx/Makefile` passed `-DNDEBUG` in `release` mode while all unit tests relied on `<assert.h>` `assert()`, which compiles to a no-op under `-DNDEBUG`.
- **JSON Parser Security/Correctness Defects (`json_min.c`):** Naive `strstr()` lookup failed to reject duplicate keys, could match keys inside string values, and did not reject embedded NUL bytes, trailing garbage, or floats passed to `uint32`/`uint64`.
- **Config Path & CLI Defects (`runtime_config.c`):** Duplicate `--config` or missing `--config` value handling was incomplete, and relative `policy_bundle_path` depended on `cwd` rather than the config file directory; `..` traversal was not rejected.
- **Lifecycle, Time & Logging Defects:** `lifecycle.c` used `signal()` instead of `sigaction()` without `SA_RESTART` on POSIX/QNX; `time_util.c` had a `uint64_t` multiplication overflow risk on large QPC counters; `logger.c` did not escape quotes/newlines in JSON log messages.

### Phase 4 Findings
- **Test Skip Reporting (`test_qnx_ipc.c`):** Returned `EXIT_SUCCESS` (`0`) on non-QNX hosts when skipped instead of `77` (`SURGISIM_TEST_SKIP_CODE`).
- **IPC Handshake & Pulse Handling (`qnx_ipc.c`):** Checked `_io_connect.type` before verifying `info.msglen >= sizeof(struct _io_connect)`; ignored `_PULSE_CODE_DISCONNECT` without `ConnectDetach(pulse->scoid)`; did not validate outbound request envelope in `surgisim_ipc_client_send_recv()`.
- **Ignored Return Value (`qnx_supervisor/main.c`):** Discarded `surgisim_ipc_server_reply()` return code with `(void)`.
- **ABI Verification (`ipc_messages.h`):** Lacked `_Static_assert` compile-time checks for header/envelope sizes.

## 3. Security & Configuration Findings
- **IPC Admin Shutdown (`qnx_supervisor/main.c`):** `SHUTDOWN_REQUEST` is currently accepted from any local IPC client connecting to `/dev/name/local/surgisim/supervisor`. Documented as **ACCEPTED LIMITATION (Phase 4)** to be hardened in **Phase 12** via `_msg_info` `pid`/`uid` checks.
- **Policy Fingerprint (`policy_config.c`):** Uses 64-bit FNV-1a (non-cryptographic). Documented accurately as a change-detection fingerprint, not tamper-proof authentication (cryptographic HMAC/SHA-256 parity belongs to Phase 5/9).
- **Zero Hardcoded Operational Values:** All operational settings load from validated external JSON/CLI/env; protocol invariants (`SURGISIM_IPC_MAGIC`, `SURGISIM_IPC_PROTO_VERSION`) are centralized in `ipc_messages.h`.

## 4. Test, Build & QNX Verification Summary
- **Host Debug & Release C11 Builds (`/W4 /WX`):** **FIXED AND VERIFIED** (`test_foundation`: 5 suites passed under both `/DDEBUG` and `/DNDEBUG`; `test_protocol`: 2 suites passed; `test_qnx_ipc`: exited `77` `SKIPPED` after verifying `SURGISIM_ERR_NOT_READY`).
- **Backend & Frontend Regressions:** Backend `pytest` (`36 passed, 10 failed, 36 skipped`) and Frontend `vite build` (`9.72s`) unchanged from Phase 0 baseline.
- **QNX `qcc` Compilation & QEMU Execution:** **BLOCKED** (QNX SDP 8.0 and QEMU not installed).
