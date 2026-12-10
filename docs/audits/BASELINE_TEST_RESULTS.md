# Phase 0 Baseline Test & Build Results

**Project:** SurgiSim-RT (Baseline: SurgiSim-3D)  
**Date:** 2026-12-10  
**Host OS:** Windows (`Python 3.14.2`, `Node.js v22.19.0`, `npm 11.6.0`, `Docker 29.5.3`)  
**Policy:** Existing tests and dependency definitions were not modified.

---

## 1. Backend Dependency Installation & Test Execution

### 1.1 Dependency Installation Outcome (`backend/requirements-dev.txt`)
- **Command:** `python -m pip install -r backend\requirements-dev.txt` (in isolated scratch virtualenv)
- **Outcome:** **FAILED**
- **Root Cause:** `backend/requirements.txt` pins `pydantic==2.7.1`, which requires `pydantic-core==2.18.2`. On `Python 3.14.2` (Windows x64), no pre-built `cp314` wheel exists on PyPI for `pydantic-core==2.18.2`. `pip` fell back to building `pydantic-core` from source via `maturin`/Cargo, which failed during `Preparing metadata (pyproject.toml)` due to an SSL certificate error reaching `crates.io` (`schannel: SEC_E_UNTRUSTED_ROOT (0x80090325)`).
- **Impact:** `fastapi`, `uvicorn`, `pydantic`, `python-jose`, `passlib`, `aiosqlite`, and `httpx` could not be installed using the unmodified `requirements-dev.txt` on Python 3.14.2.

### 1.2 Backend Pytest Execution (`pytest==8.2.0` installed standalone)
- **Command:** `python -m pytest tests/ -v` (working directory: `backend/`)
- **Python Version:** `3.14.2`
- **Total Collected:** 82 items (`test_all.py`: 46 tests; `test_api.py`: 36 tests)
- **Summary:** **36 passed, 10 failed, 36 skipped, 48 warnings** in `1.44s`

#### Detailed Results by Suite

| Suite | Passed | Failed | Skipped | Notes |
|---|---|---|---|---|
| `tests/test_all.py` | 36 | 10 | 0 | Unit & orchestrator tests (stdlib only) |
| `tests/test_api.py` | 0 | 0 | 36 | Skipped via `pytestmark` (`httpx` / `fastapi` not installed) |

#### Failed Tests Investigation (`tests/test_all.py`)

| Test | Failure Cause | Classification |
|---|---|---|
| `TestRiskAnalysisAgent::test_nan_coordinate_raises` | `RiskAnalysisAgent.analyze()` does not check `math.isfinite`; it converts `math.nan` via `float()` and computes `NaN` distance instead of raising `ValueError("Non-finite")`. | **Actual application defect** (validation exists only in `main.py` Pydantic validator, not in the agent). |
| `TestRiskAnalysisAgent::test_inf_coordinate_raises` | Same as above for `math.inf`. | **Actual application defect**. |
| `TestExplainabilityAgent::test_explanation_schema` | Asserts `"action_summary" in expl`. `ExplainabilityAgent.explain()` (`backend/agents/explainability_agent.py`) does not return an `action_summary` key. | **Actual contract mismatch** (also affects `frontend/src/components/ExplanationPanel.jsx:47`). |
| `TestOrchestrator::test_full_pipeline_safe_action` | `AgentOrchestrator.run_input_agent`, `run_anatomy_agent`, and `run_full_pipeline` are `async def` (`backend/agents/orchestrator.py`), but `test_all.py` calls them synchronously without `await` / `asyncio.run()`. | **Outdated test** after v1.0.0 async refactoring. |
| `TestOrchestrator::test_full_pipeline_blocked_action` | Same async/sync mismatch. | **Outdated test**. |
| `TestOrchestrator::test_action_counter_increments` | Same async/sync mismatch (`state.action_counter` remains `0`). | **Outdated test**. |
| `TestOrchestrator::test_audit_log_populated` | Same async/sync mismatch (`state.audit_log` remains `[]`). | **Outdated test**. |
| `TestOrchestrator::test_auto_init_when_no_patient` | Same async/sync mismatch. | **Outdated test**. |
| `TestOrchestrator::test_reset_clears_state` | Same async/sync mismatch (`state.action_counter` is `0` before `reset()`). | **Outdated test**. |
| `TestOrchestrator::test_high_risk_count_tracked` | Same async/sync mismatch (`state.high_risk_count` remains `0`). | **Outdated test**. |

> **Note on `TestOrchestrator::test_report_structure`:** Marked `PASSED` only because `orc.run_full_pipeline(...)` was unawaited (yielding a coroutine object) and `orc.generate_report()` still returned a dict with `total_actions=0`, satisfying the loose key-existence assertions.

#### Warnings Observed (48 total)
- `RuntimeWarning`: Coroutines `AgentOrchestrator.run_input_agent`, `run_anatomy_agent`, and `run_full_pipeline` were never awaited in `test_all.py`.
- `DeprecationWarning` (`backend/core/state.py:22`): `datetime.datetime.utcnow()` is deprecated in Python 3.14.

### 1.3 `tests/test_api.py` Static Inspection Findings
Even if `httpx` were installed, `test_api.py` contains outdated assumptions against `backend/main.py`:
- Tests legacy unprefixed routes `/health` (`line 71`), `/patient/demo` (`line 130`), `/simulate` (`line 212`), `/audit-log` (`line 264`) — none of these exist in `backend/main.py` (all routes use `/v1/*`).
- Calls `POST /v1/simulate` without `Authorization` header (`line 331`), whereas `main.py:177` requires `Depends(get_current_user)`.
- Asserts `total_entries`, `page`, `per_page`, `total_pages` in `/v1/audit-log` (`lines 247-251`), whereas `main.py:203-206` returns only `{"total": ..., "entries": ...}`.
- Asserts `"session_id" in r.json()` on `POST /v1/reset` (`line 305`), whereas `main.py:220` returns `{"status": "reset"}`.
- Asserts `"critical_zones" in data` at top level of `/v1/patient/demo` (`line 93`) and `"request_id" in data` in `/v1/simulate` (`line 170`), whereas `main.py` nests `critical_zones` inside `anatomy_model` and does not include `request_id` in the JSON body.

---

## 2. Frontend Dependency Installation, Build & Lint Results

- **Working Directory:** `frontend/`
- **Node / npm:** `v22.19.0` / `11.6.0`

### 2.1 Dependency Installation
- **Command:** `npm ci`
- **Outcome:** **PASSED** (`added 276 packages in 19s`, exit code `0`)
- **Warnings:** `npm warn deprecated three-mesh-bvh@0.7.8: Deprecated due to three.js version incompatibility. Please use v0.8.0, instead.`

### 2.2 Production Build
- **Command:** `npm run build` (`vite build`, Vite `v5.4.21`)
- **Outcome:** **PASSED** (`680 modules transformed`, `built in 10.57s`, exit code `0`)
- **Artifacts:**
  - `dist/index.html` (`0.74 kB | gzip: 0.42 kB`)
  - `dist/assets/index-CR7vdZTn.css` (`21.40 kB | gzip: 4.68 kB`)
  - `dist/assets/index-C4PBdJKY.js` (`1,059.54 kB | gzip: 296.68 kB | map: 3,334.73 kB`)
- **Warnings:** Vite bundle chunk size warning (> 500 kB minified).

### 2.3 Lint & Unit/Browser Tests
- **Outcome:** **NOT CONFIGURED / MISSING**
- `frontend/package.json` defines only `dev`, `build`, and `preview`. No `lint`, `eslint`, `vitest`, `jest`, or `playwright` scripts or dependencies exist.

---

## 3. Full Application Runtime Verification (Task 0.7)

- **Status:** **BLOCKED**
- **Reason:** Backend server (`uvicorn main:app`) cannot be started on the host Python `3.14.2` environment because `backend/requirements.txt` (`pydantic==2.7.1` / `pydantic-core==2.18.2`) fails to install, and `docker compose` is unavailable (`docker: unknown command: docker compose`, plus `.docker/config.json: Access is denied` in sandbox).
- **Verified Static Gaps:** Even without runtime execution, static code inspection confirms `ExplanationPanel.jsx` expects `action_summary`, `why_dangerous`, `distance`, `severity`, and `step.step` which `ExplainabilityAgent` does not emit.

---

## 4. Docker & QNX Environment Verification Summary

- **Docker:** `Docker version 29.5.3, build d1c06ef` installed, but `docker compose` subcommand returned `unknown command: docker compose`. Static audit of `docker-compose.yml` found a broken healthcheck (`curl -f http://localhost:8000/health`: `curl` is not installed in `python:3.12-slim` and `/health` route does not exist).
- **QNX SDP 8.0 / QEMU:** **NOT INSTALLED** (`QNX_HOST`, `QNX_TARGET`, `QNX_CONFIGURATION` unset; `qcc`, `q++`, `make`, `qemu-system-x86_64`, `mkqnximage` all `NOT FOUND`; `C:\qnx800`, `C:\Program Files\qemu` not found).
