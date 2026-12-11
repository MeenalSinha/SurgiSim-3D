# Non-Functional Requirements — SurgiSim-RT

**Project:** SurgiSim-RT  
**Date:** 2026-12-10

> **Honest Benchmarking Policy:** Performance targets that depend on QNX SDP 8.0 and QEMU x86_64 hardware/emulation characteristics are explicitly marked `TBD — TO BE ESTABLISHED THROUGH PHASE-SPECIFIC BENCHMARKING` until measured in Phase 17.

| ID | Category | Requirement | Target / Criteria | Verification Method |
|---|---|---|---|---|
| **NFR-001** | **Reliability** | Fail-closed safety invariant: any QNX unavailability, timeout, CRC/schema error, or policy mismatch must result in `FAIL_CLOSED` (`can_proceed = false`). | 100% of fault cases fail closed | Fault-injection suite (Phase 16) |
| **NFR-002** | **Reliability** | Process isolation: QNX safety supervisor runs in an isolated OS process/VM separate from Python FastAPI. | Crash in Python does not corrupt QNX policy state; crash in QNX is detected by Gateway/Watchdog | Process kill & recovery test |
| **NFR-003** | **Reliability** | Graceful shutdown and DB transaction atomicity: in-flight requests drain cleanly and partial audit writes do not corrupt session state. | Zero orphaned/corrupt DB rows on SIGTERM | Lifecycle & DB transaction test |
| **NFR-004** | **Performance** | QNX Safety Supervisor decision-processing latency (measured via `CLOCK_MONOTONIC`). | `TBD (BLOCKED on QNX 8.0/QEMU)`; Host C11 Release preliminary: `p50=0.0003 ms`, `p95=0.0004 ms`, `p99=0.0004 ms` (`benchmarks/results/host/safety_engine_host.json`) | Phase 17 QNX benchmark (Host C11 preliminary measured; QNX BLOCKED) |
| **NFR-005** | **Performance** | Native QNX IPC round-trip latency (`MsgSend` -> `MsgReceive` -> `MsgReply`). | `TBD (BLOCKED on QNX 8.0/QEMU)` | Phase 17 QNX IPC benchmark (`BLOCKED`) |
| **NFR-006** | **Performance** | Host-to-QNX bridge + end-to-end `/v1/simulate` latency and throughput. | Host preliminary (`QNX_TEST_DOUBLE` + SQLite, 0 errors, `2026-12-11T08:04Z–08:05Z`): Bridge `p50=0.2146 ms`, `p95=0.4428 ms`, `4,089.70 rps`; E2E `/v1/simulate` `p50=65.7686 ms`, `p95=82.4883 ms`, `15.79 rps`; Concurrency=4 `29.55 rps` | Phase 17 load & latency test (Host preliminary; live QNX bridge `BLOCKED`) |
| **NFR-007** | **Performance** | Real-time scheduling jitter and memory footprint on QNX 8.0 (`SCHED_FIFO`). | `TBD (BLOCKED on QNX 8.0/QEMU)`; Host Python `tracemalloc` peak `6.5 MB` | Phase 17 jitter & memory test (`QNX BLOCKED`) |
| **NFR-008** | **Security** | No hardcoded secrets or default production credentials anywhere in source or frontend bundle. | 0 hardcoded secrets in static scan | Secret scan + config startup test |
| **NFR-009** | **Security** | All protected endpoints require valid JWT (`HS256`/`RS256`), RBAC, and session ownership verification. | 100% protected routes reject unauthenticated/cross-user calls | API security test suite |
| **NFR-010** | **Security** | Replay & tampering protection on Host-to-QNX protocol (request correlation ID, monotonic sequence, integrity check / HMAC or mTLS). | Tampered or replayed messages rejected by QNX Gateway | Protocol security test |
| **NFR-011** | **Maintainability** | Modular separation of concerns, strong typing (Pydantic v2, C11/C++17), versioned schemas, and reproducible builds. | All modules type-checked/linted; deterministic build scripts | CI lint & build checks |
| **NFR-012** | **Compatibility** | Native QNX subsystem targets QNX SDP 8.0 (`x86_64`) running on QEMU x86_64; host supports Python 3.12+ / Docker; frontend supports modern WebGL2 browsers. | Clean compile with `qcc`/`q++`, boot on QEMU, Vite build passes | Cross-compile + QEMU boot + browser test |
