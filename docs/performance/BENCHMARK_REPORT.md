# Phase 17 Performance Benchmark Report

**Environment:** Windows 11 (`10.0.26300`, AMD64, 16 CPUs), Python `3.14.2`, MSVC `19.50` Release  
**QNX Toolchain / QEMU:** **BLOCKED** (Not installed on host)

## Latest Measured Host Preliminary Results (`error_count = 0`)

| Benchmark | Run UTC | Samples | `min (ms)` | `p50 (ms)` | `p95 (ms)` | `p99 (ms)` | `max (ms)` | Throughput |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Host C11 `safety_engine` | Release MSVC | 2,000 | 0.0003 | 0.0003 | 0.0004 | 0.0004 | 0.0125 | 2,965,599.05 rps |
| Bridge TCP/SRT1/HMAC (`QNX_TEST_DOUBLE`) | `20261211T080454Z` | 100 | 0.1149 | 0.2146 | 0.4428 | 0.5793 | 0.7161 | 4,089.70 rps |
| End-to-End `/v1/simulate` (SQLite) | `20261211T080504Z` | 100 | 33.9722 | 65.7686 | 82.4883 | 86.2395 | 107.7227 | 15.79 rps |
| Concurrent Sessions (`concurrency=4`) | `20261211T080511Z` | 100 | 55.2346 | 137.2044 | 150.7641 | 153.0391 | 161.2118 | 29.55 rps |

*Note on Historical Runs:* Initial host baseline runs (`07:02Z`–`07:22Z`, prior to ephemeral HMAC key & timestamped `history/` archival) measured Bridge `p50=0.4266 ms`, E2E `p50=75.981 ms`, and Concurrency=4 `p50=143.3168 ms`. Historical raw snapshots are archived automatically in `benchmarks/results/host/history/`.

## Blocked QNX Native Targets

- Native QNX IPC roundtrip (`NFR-004` / `NFR-005`): **BLOCKED**
- Native QNX `SCHED_FIFO` scheduling jitter (`NFR-007`): **BLOCKED**
- Native QNX supervisor/gateway/monitor sustained load: **BLOCKED**
