# Phase 17 Test Evidence

Raw outputs stored in `benchmarks/results/host/`:
- `safety_engine_host.{json,csv}`: 2000 samples (`0` errors), `min=0.0003 ms`, `p50=0.0003 ms`, `p95=0.0004 ms`, `p99=0.0004 ms`, `max=0.0125 ms`, `2,965,599.05 rps` (Host Windows C11 Release).
- `bridge_roundtrip.{json,csv}`: 100 samples (`0` errors), `min=0.1659 ms`, `p50=0.4266 ms`, `p95=0.8568 ms`, `p99=1.3346 ms`, `max=1.5427 ms`, `2,230.12 rps` (`QNX_TEST_DOUBLE`).
- `end_to_end_api.{json,csv}`: 100 samples (`0` errors), `min=38.4448 ms`, `p50=75.981 ms`, `p95=116.8443 ms`, `p99=133.0736 ms`, `max=142.119 ms`, `12.96 rps`, `python_heap_peak_mb=6.453`.
- `concurrency_load.{json,csv}`: `concurrency=4`, 100 samples (`0` errors), `min=57.5176 ms`, `p50=143.3168 ms`, `p95=161.822 ms`, `p99=166.1248 ms`, `max=166.6537 ms`, `29.90 rps`.
