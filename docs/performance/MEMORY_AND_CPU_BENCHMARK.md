# Memory & CPU Utilization Benchmark (Phase 17)

**Host Python End-to-End `tracemalloc` Measurement ([end_to_end_api.json](../../benchmarks/results/host/end_to_end_api.json), `generated_at_utc: 20261211T080504Z`):**
- `python_heap_current_mb`: `5.293 MB`
- `python_heap_peak_mb`: `6.5 MB` (across 100 measured `/v1/simulate` requests + 7-agent orchestration + SQLite persistence; earlier `20261211T070309Z` run measured `6.453 MB` peak)

**Native QNX Process Footprint:** **BLOCKED** (requires QNX SDP 8.0 / QEMU target).
