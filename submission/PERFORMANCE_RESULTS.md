# Performance Results (`v2.2.0`)

**All measurements below are host Windows 11 preliminary baselines (`error_count = 0`). Native QNX 8.0 / QEMU performance metrics remain BLOCKED (`TBD`).**

| Benchmark | Tier | Samples | `p50 (ms)` | `p95 (ms)` | `p99 (ms)` | Throughput |
|---|---|---:|---:|---:|---:|---:|
| C11 `surgisim_safety_engine_evaluate` | Host Windows Release | 2,000 | 0.0003 | 0.0004 | 0.0004 | 2,965,599.05 rps |
| TCP/SRT1/HMAC Bridge | Host `QNX_TEST_DOUBLE` | 100 | 0.2146 | 0.4428 | 0.5793 | 4,089.70 rps |
| End-to-End `/v1/simulate` (SQLite) | Host FastAPI + `QNX_TEST_DOUBLE` | 100 | 65.7686 | 82.4883 | 86.2395 | 15.79 rps |
| Concurrent Sessions (`concurrency=4`) | Host FastAPI + `QNX_TEST_DOUBLE` | 100 | 137.2044 | 150.7641 | 153.0391 | 29.55 rps |
| Native QNX IPC / `SCHED_FIFO` Jitter | QNX SDP 8.0 / QEMU | — | `TBD` | `TBD` | `TBD` | **BLOCKED** |
