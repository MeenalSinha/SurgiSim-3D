# Benchmark Methodology (Phase 17)

1. **Monotonic Clocks:** C11 uses `surgisim_monotonic_ns()`; Python uses `time.perf_counter_ns()`.
2. **Warm-up Separation:** Warm-up iterations execute before timed sample collection to exclude cold imports, JIT/page-fault warm-up, and initial DB migrations.
3. **Summary Metrics:** `min`, `mean`, `median` (`p50`), `p90`, `p95`, `p99`, `max`, `stdev`, `throughput_rps`, and `error_count` (`0` errors required for valid baselines).
4. **Honest Tier Labeling:** Host Windows results are tagged `host_windows_preliminary`; QNX 8.0 native metrics remain `TBD (BLOCKED)` until executed on QNX SDP 8.0 / QEMU.
