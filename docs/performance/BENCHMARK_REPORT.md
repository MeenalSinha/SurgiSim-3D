# Phase 17 Performance Benchmark Report

**Environment:** Windows 11 (`10.0.26300`, AMD64, 16 CPUs), Python `3.14.2`, MSVC `19.50` Release  
**QNX Toolchain / QEMU:** **BLOCKED** (Not installed on host)

## Measured Host Preliminary Results (`error_count = 0`)

| Benchmark | Samples | `min (ms)` | `p50 (ms)` | `p95 (ms)` | `p99 (ms)` | `max (ms)` | Throughput |
|---|---|---|---|---|---|---|---|
| Host C11 `safety_engine` | 2000 | 0.0003 | 0.0003 | 0.0004 | 0.0004 | 0.0125 | 2,965,599.05 rps |
| Bridge TCP/SRT1/HMAC (`QNX_TEST_DOUBLE`) | 100 | 0.1659 | 0.4266 | 0.8568 | 1.3346 | 1.5427 | 2,230.12 rps |
| End-to-End `/v1/simulate` (SQLite) | 100 | 38.4448 | 75.9810 | 116.8443 | 133.0736 | 142.1190 | 12.96 rps |
| Concurrent Sessions (`concurrency=4`) | 100 | 57.5176 | 143.3168 | 161.8220 | 166.1248 | 166.6537 | 29.90 rps |

## Blocked QNX Native Targets

- Native QNX IPC roundtrip (`NFR-004`): **BLOCKED**
- Native QNX `SCHED_FIFO` scheduling jitter (`NFR-005`): **BLOCKED**
- Native QNX supervisor/gateway/monitor sustained load (`NFR-007`): **BLOCKED**
