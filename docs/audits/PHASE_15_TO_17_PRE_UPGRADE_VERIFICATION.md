# Phases 15–17 Pre-Upgrade Verification Report

**Date:** 2026-12-11  
**Target Upgrade:** Phases 18–20 (Deployment, CI/CD, Release & Hackathon Submission)  
**Host Environment:** Windows 11 (`10.0.26300`, AMD64), Python `3.14.2`, Node `v22.19.0`, Docker `29.5.3`  
**QNX Toolchain / QEMU:** `QNX_HOST`, `QNX_TARGET`, `qcc`, `mkqnximage`, `qemu-system-x86_64` — **NOT INSTALLED (BLOCKED)**

## 1. Phase 15–17 Independent Re-Verification

| Area | Command / Evidence | Result | Notes |
|---|---|---|---|
| **Backend Pytest** | `pytest -q` (in `backend/`) | **132 passed, 1 skipped** (`10.75s`) | `test_phase11_postgresql.py` skipped without `TEST_POSTGRES_URL` |
| **Live PostgreSQL 17.9** | Verified in Phase 15–17 | **1 passed** (`3.03s`) | Migrations, triggers, ownership, concurrency |
| **Fault Injection (Phase 16)** | `pytest tests/fault_injection/scenarios -v` | **15 passed** (`3.19s`) | Host + `QNX_TEST_DOUBLE`; native QNX fault injection **BLOCKED** |
| **Phase 17 Benchmarks (Re-run)** | `bridge_roundtrip`, `end_to_end_api`, `concurrency_load` | **0 errors** | Bridge `p50=0.2146 ms` (`4089.7 rps`), E2E `p50=65.7686 ms` (`15.79 rps`, peak `6.5 MB`), Concurrency=4 `p50=137.2044 ms` (`29.55 rps`) |
| **QNX Native / QEMU** | Toolchain check | **BLOCKED** | QNX SDP 8.0 and QEMU unavailable on host |

## 2. Phase 17 Configuration Repairs Applied

1. **`benchmarks/common/benchmark_config.py`:** Replaced the fixed default HMAC string with `_ephemeral_bench_hmac_key()` generating an ephemeral 32-byte hex key per run (with explicit `SURGISIM_BENCH_HMAC_KEY` override `>= 32` bytes), strictly isolated to `QNX_TEST_DOUBLE`.
2. **`benchmarks/common/result_writer.py`:** Added timestamped archival under `benchmarks/results/<tier>/history/<name>_<ts>.{json,csv}` alongside latest `{name}.{json,csv}` so repeated runs preserve historical evidence.

## 3. Gate Decision

**APPROVED TO PROCEED TO PHASE 18** — All host-verifiable Phase 15–17 gates pass cleanly (`0` critical/high software defects open); QNX SDP 8.0 / QEMU remains explicitly **BLOCKED**.
