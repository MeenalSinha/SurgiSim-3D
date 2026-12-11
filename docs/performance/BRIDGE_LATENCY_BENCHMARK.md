# FastAPI-to-QNX Bridge Latency Benchmark (Phase 17)

**Target Note:** Host Python `QnxBridgeClient` <-> `QnxTestDoubleServer` (`QNX_TEST_DOUBLE` loopback TCP/SRT1/HMAC-SHA256 with ephemeral per-run key).  
**Raw Output:** [bridge_roundtrip.json](../../benchmarks/results/host/bridge_roundtrip.json), [bridge_roundtrip.csv](../../benchmarks/results/host/bridge_roundtrip.csv)

## Latest Run (`generated_at_utc: 20261211T080454Z`)

| Metric | Value |
|---|---|
| Warmup / Samples | 10 / 100 |
| Errors | 0 |
| `min` | `0.1149 ms` |
| `p50` | `0.2146 ms` |
| `p95` | `0.4428 ms` |
| `p99` | `0.5793 ms` |
| `max` | `0.7161 ms` |
| Throughput | `4,089.70 rps` |

*Initial Run Reference (`20261211T070254Z`, archived prior to history writer upgrade):* `100` samples, `0` errors, `p50=0.4266 ms`, `p95=0.8568 ms`, `p99=1.3346 ms`, `2,230.12 rps`.
