# Safety Supervisor Benchmark (Phase 17)

- **Native QNX 8.0 `qnx_supervisor` Execution:** **BLOCKED** (QNX SDP 8.0 / QEMU not installed on host).
- **Host Windows C11 Release (`MSVC 19.50`) Preliminary Measurement (`benchmarks/results/host/safety_engine_host.json`):**
  - Warmup: `200`, Measured: `2000`, Errors: `0`
  - `min`: `0.000300 ms` (`300 ns`)
  - `mean`: `0.000337 ms`
  - `p50`: `0.000300 ms`
  - `p95`: `0.000400 ms`
  - `p99`: `0.000400 ms`
  - `max`: `0.012500 ms`
  - `throughput`: `2,965,599.05 rps`

Note: Host C11 evaluation timing measures `surgisim_safety_engine_evaluate()` in isolation without QNX `MsgReceive`/`MsgReply` IPC or `SCHED_FIFO` scheduling.
