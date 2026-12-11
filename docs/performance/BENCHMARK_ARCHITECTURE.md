# Benchmark Architecture (Phase 17)

**Harness Root:** [benchmarks/](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/benchmarks/)  
**Raw Results:** [benchmarks/results/host/](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/benchmarks/results/host/)

| Component | File | Scope |
|---|---|---|
| Host C11 Safety Engine | `benchmarks/qnx/benchmark_safety_engine.c` | `surgisim_safety_engine_evaluate` Release MSVC host timing (`200` warmup, `2000` measured) |
| Bridge TCP/SRT1/HMAC | `benchmarks/bridge/benchmark_tcp_roundtrip.py` | Python `QnxBridgeClient` <-> `QnxTestDoubleServer` (`10` warmup, `100` measured) |
| End-to-End FastAPI | `benchmarks/backend/benchmark_end_to_end.py` | `POST /v1/simulate` across 7 agents + SQLite + `QNX_TEST_DOUBLE` (`10` warmup, `100` measured) |
| Concurrent Sessions Load | `benchmarks/load/benchmark_concurrency.py` | `concurrency=4`, `100` measured multi-session requests |
| Native QNX / QEMU Benchmarks | N/A | **BLOCKED** (QNX SDP 8.0 / QEMU unavailable on host) |
