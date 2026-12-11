# SurgiSim-RT Performance Benchmarks (Phase 17)

## Execution Tiers
- `benchmarks/results/host/`: Preliminary host-Windows measurements (Python FastAPI, `QNX_TEST_DOUBLE` SRT1+HMAC TCP bridge, SQLite WAL).
- `benchmarks/results/qemu/`: Reserved for QNX 8.0 QEMU x86_64 measurements (**BLOCKED** pending QNX SDP 8.0 / QEMU).
- `benchmarks/results/native_qnx/`: Reserved for physical QNX target measurements (**BLOCKED** pending QNX hardware).

## Running Benchmarks
```powershell
python benchmarks/bridge/benchmark_tcp_roundtrip.py
python benchmarks/backend/benchmark_end_to_end.py
```
Configurable via `SURGISIM_BENCH_WARMUP` (default `10`), `SURGISIM_BENCH_SAMPLES` (default `100`), `SURGISIM_BENCH_CONCURRENCY` (default `4`).
