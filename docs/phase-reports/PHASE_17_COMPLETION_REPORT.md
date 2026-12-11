# Phase 17 Completion Report — Performance Benchmarking

**Status:** **PASS (Host Preliminary Baselines)**; **BLOCKED (Native QNX 8.0 / QEMU)**.

## Key Deliverables

- `benchmarks/qnx/benchmark_safety_engine.c` (Release C11 `surgisim_safety_engine_evaluate` host timing)
- `benchmarks/bridge/benchmark_tcp_roundtrip.py`
- `benchmarks/backend/benchmark_end_to_end.py`
- `benchmarks/load/benchmark_concurrency.py`
- Raw JSON & CSV outputs in `benchmarks/results/host/`
- Root-cause fix resolved during Phase 17:
  - `backend/agents/orchestrator.py`: Scoped `action_id` per `session_id` (`{session_id}-ACT-{action_num:04d}` / sha256 prefix) to eliminate cross-session `proposed_actions.id` `IntegrityError` (`503`) under concurrent multi-session load.
