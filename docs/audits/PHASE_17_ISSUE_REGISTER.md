# Phase 17 Issue Register

| ID | Component | Symptom | Root Cause | Resolution | Status |
|---|---|---|---|---|---|
| P17-001 | `backend/agents/orchestrator.py` | Concurrent multi-session `/v1/simulate` returned `503` (`UNIQUE constraint failed: proposed_actions.id`) | `action_id = f"ACT-{action_num:04d}"` collided across distinct sessions (`LOAD-S-0` vs `LOAD-S-1`) | Scoped `action_id` to `{session_id}-ACT-{action_num:04d}` (or sha256 prefix if >64 chars) | **FIXED AND VERIFIED** |
| P17-002 | QNX Native Benchmarks (`NFR-004`, `NFR-005`, `NFR-007`) | Native IPC, `SCHED_FIFO` jitter, and QNX runtime load not measurable | QNX SDP 8.0 / QEMU unavailable on host | Left `TBD (BLOCKED)` in `NON_FUNCTIONAL_REQUIREMENTS.md` and `BENCHMARK_REPORT.md` | **BLOCKED** |
