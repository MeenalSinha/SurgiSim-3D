# Phase 8 Telemetry & Metrics Test Evidence

- **Host Debug & Release (`/W4 /WX`, `-DNDEBUG` active assertions):**
  - `test_telemetry_ring_and_hist()`: **PASS** — sequence assignment (`1..5`), overflow drop-oldest (`events_dropped == 2`, `critical_events_dropped == 1`), `read_since()` ordering, latency histogram (`min_ns = 50`, `max_ns = 2000`, bucket counts `[1, 1, 0, 1]`, `deadline_misses = 1`).
  - `test_protocol_rel.exe`: **PASS** (2 suites) — protocol v2 (`SURGISIM_IPC_PROTO_VERSION = 2`) header & envelope validation.
- **QNX Multi-Process Metrics Query & Resource Measurement on QEMU:** **BLOCKED** (QNX SDP 8.0 & QEMU not installed).
