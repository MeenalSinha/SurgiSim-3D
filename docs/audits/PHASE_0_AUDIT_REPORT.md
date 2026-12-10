# Phase 0 Audit Report — SurgiSim-3D Baseline Assessment

**Project:** SurgiSim-RT (Evolving from SurgiSim-3D)  
**Date:** 2026-12-10  
**Scope:** Strictly investigative baseline audit (no production code modified).  
**Supporting Artifacts:**
- [BASELINE_TEST_RESULTS.md](BASELINE_TEST_RESULTS.md)
- [CONFIGURATION_AUDIT.md](CONFIGURATION_AUDIT.md)
- [TECHNICAL_DEBT_REGISTER.md](TECHNICAL_DEBT_REGISTER.md)

---

## 1. Executive Summary

SurgiSim-3D is a functional prototype combining a React 18 + Three.js (`@react-three/fiber`) frontend with a FastAPI backend and a 7-agent sequential Python pipeline backed by `aiosqlite`. However, the baseline audit reveals **critical gaps** that must be resolved before and during the evolution to SurgiSim-RT:

1. **Security & Fail-Open Defaults:** Hardcoded fallback `admin`/`surgisim_admin` credentials exist in both backend seeding and frontend auto-login (`App.jsx`), `JWT_SECRET` has a static fallback in non-production mode, several state-mutating endpoints lack authentication, and a missing `compliance_rules.json` silently defaults to `APPROVED`.
2. **Broken Backend Test & Dependency Baseline:** `backend/requirements.txt` (`pydantic==2.7.1`) fails to install on the host `Python 3.14.2` due to missing `pydantic-core==2.18.2` wheels. Running `pytest` on `test_all.py` yields **36 passed, 10 failed, 36 skipped (`test_api.py`)** due to unawaited `async` orchestrator calls, missing `NaN`/`Inf` validation in `RiskAnalysisAgent`, and a missing `action_summary` key in `ExplainabilityAgent`.
3. **Frontend Build vs. Runtime Contract:** `npm ci` and `npm run build` succeed cleanly, but `ExplanationPanel.jsx` expects fields (`action_summary`, `why_dangerous`, `distance`, `severity`, `step.step`) that `ExplainabilityAgent` does not produce, and `OrganViewer.jsx` scales critical zone spheres by `0.75 * radius` instead of `patient_adjusted_radius`.
4. **Documentation Drift:** `README.md`, `CHANGELOG.md`, and `docs/*.md` contain inaccurate claims (e.g., claiming SQLAlchemy is used, claiming hardcoded admin credentials were removed, and documenting non-existent `/health` or legacy routes).
5. **QNX 8.0 Environment:** Neither QNX SDP 8.0 (`qcc`, `q++`, `mkqnximage`) nor QEMU (`qemu-system-x86_64`) is currently installed on this Windows host.

---

## 2. Repository Inventory

| Component | Existing files | Purpose | Current status | Known issues |
|---|---|---|---|---|
| **Backend API** | `backend/main.py`, `backend/api/auth.py` | FastAPI app, lifespan, Pydantic schemas, `/v1/*` routes, OAuth2 token endpoint | Implemented | Unprotected routes (`/v1/patient/load`, `/v1/audit-log`, `/v1/reset`); no session ownership check; `docker-compose.yml` `/health` mismatch. |
| **Core & Persistence** | `backend/core/database.py`, `session_store.py`, `state.py`, `security.py`, `seeding.py`, `logging.py` | `aiosqlite` persistence, `SimulationState`, JWT/PBKDF2 auth, admin seeding, JSON logging | Implemented (prototype) | Hardcoded `JWT_SECRET` & `surgisim_admin` fallbacks; `delete()` is a no-op; `INSERT OR REPLACE` makes audit log mutable; `utcnow()` deprecated. |
| **Middleware** | `backend/middleware/rate_limit.py`, `request_id.py` | In-memory IP token-bucket rate limiter (60/min on `/simulate`, `/v1/simulate`), `X-Request-ID` ContextVar | Implemented | Rate limiter is in-process only (not multi-worker safe) and parameters are hardcoded. |
| **7-Agent Pipeline** | `backend/agents/orchestrator.py` + 7 agent files | Sequential analytical & guardrail pipeline | Implemented | `RiskAnalysisAgent` ignores `risk_models.json` and lacks `NaN`/`Inf` guard; `ComplianceGuardrailAgent` fails open if rules JSON missing; `ExplainabilityAgent` schema mismatches UI. |
| **Data Definitions** | `backend/data/*.json` (6 files) | Synthetic anatomy, clinical guidelines, compliance rules, demo patient, templates, risk model params | Present | `risk_models.json` is unused by code; no JSON schema validation at startup. |
| **Backend Tests** | `backend/tests/test_all.py`, `test_api.py` | Unit tests for agents/state and FastAPI `TestClient` integration tests | Broken / Stale | 10 failures in `test_all.py`; 36 skipped in `test_api.py` (plus stale routes/schemas). |
| **Frontend App** | `frontend/src/App.jsx`, `utils/api.js`, `components/*.jsx` (10 components), `styles/index.css` | React 18 + Vite + Tailwind + Three.js (`@react-three/fiber`) UI | Builds cleanly | Auto-logins as `admin`; `ExplanationPanel` contract mismatch; `OrganViewer` `0.75 * radius` mismatch; no lint or test scripts. |
| **Infrastructure** | `docker-compose.yml`, `backend/Dockerfile`, `frontend/Dockerfile`, `.env.example`, `start.sh`, `start.bat` | Containerization and local dev startup | Broken healthcheck | `docker-compose.yml` healthcheck calls missing `curl` on non-existent `/health`. |
| **Documentation** | `README.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `ARCHITECTURE_NOTES.md`, `docs/*.md` | Project docs and example JSON | Outdated | Inaccurate claims vs. actual source code. |

---

## 3. Existing Architecture

```mermaid
flowchart LR
    Browser["React 18 + R3F Frontend<br/>(Port 5173 / 80)"] -->|HTTP + Bearer JWT| FastAPI["FastAPI App<br/>(backend/main.py, Port 8000)"]
    FastAPI --> MW["RequestID + RateLimit<br/>Middleware"]
    FastAPI --> Auth["OAuth2 / JWT Auth<br/>(api/auth.py)"]
    FastAPI --> Orc["AgentOrchestrator<br/>(7-Agent Sequential Pipeline)"]
    Orc --> Store["SQLiteSessionStore<br/>(core/session_store.py)"]
    Store --> DB[("aiosqlite<br/>surgisim.db")]
    Orc --> DB
```

---

## 4. Frontend Assessment

- **Stack:** React `18.3.1`, Vite `5.2.11` (`5.4.21` resolved), Three.js `0.165.0`, `@react-three/fiber` `8.16.8`, `@react-three/drei` `9.105.6`, Tailwind CSS `3.4.4`, Axios `1.7.2`.
- **State Management:** Local React `useState` / `useRef` in `App.jsx`. No Redux/Zustand. `pendingRef` prevents double-click concurrent submissions.
- **Authentication Flow:** On mount, `App.jsx:36-40` silently logs in using `VITE_DEMO_USER || 'admin'` and `VITE_DEMO_PASS || 'surgisim_admin'`, storing the JWT in `localStorage` (`surgisim_token`).
- **3D Visualization (`OrganViewer.jsx`):**
  - Renders procedural `SphereGeometry` meshes for `liver`, `brain`, and `kidney` (ignoring `anatomyModel.dimensions`).
  - Renders `CriticalZone` spheres using `zone.radius * 0.75` (`line 136`) rather than `zone.patient_adjusted_radius`, creating a visual-vs-mathematical discrepancy.
  - Includes a `CanvasErrorBoundary` (`lines 21-50`) for WebGL context failures.
- **UI Contract Gaps:** `ExplanationPanel.jsx` references `expl.action_summary`, `s.why_dangerous`, `s.distance`, `s.severity`, and `step.step`, none of which are returned by `ExplainabilityAgent`.

---

## 5. Backend Assessment

### Endpoint Inventory (`backend/main.py` & `backend/api/auth.py`)

| Method & Path | Auth Required | Purpose | Issues |
|---|---|---|---|
| `GET /` | No | Root status JSON | None |
| `GET /v1/health` | No | Health check + `request_id` | Does not check DB connectivity |
| `POST /v1/token` | No | OAuth2 password login -> JWT | No brute-force / login rate limit |
| `GET /v1/patient/demo` | No | Loads `DEMO` session & anatomy | Mutates `DEMO` session without auth |
| `POST /v1/patient/load` | **No** | Loads custom patient into `session_id` | Unauthenticated session creation/overwrite |
| `POST /v1/simulate` | Yes (`get_current_user`) | Runs 7-agent pipeline on `(x, y, z, action_type)` | No check that `current_user` owns `patient_id` session |
| `GET /v1/audit-log` | **No** | Paginated audit entries for `patient_id` | Unauthenticated access to audit trail |
| `GET /v1/report` | Yes (`get_current_user`) | Generates session summary report | No session ownership check |
| `POST /v1/reset` | **No** | Resets `patient_id` session to `DEMO` | Unauthenticated destructive reset of any session |

---

## 6. Seven-Agent Assessment

| # | Agent | Responsibility | Inputs | Outputs | Side Effects & Limitations |
|---|---|---|---|---|---|
| 1 | `InputAgent` (`input_agent.py`) | Normalizes patient metadata & computes baseline risk | `raw_data` dict | `patient_profile` dict | Crashes (`KeyError`) if `clinical_guidelines.json` missing; hardcoded age thresholds (`50`, `65`). |
| 2 | `AnatomyAgent` (`anatomy_agent.py`) | Loads synthetic organ zones/corridors & adjusts radii | `patient_profile` | `anatomy_model` dict | `surface_mesh` metadata (`vertices: 2048`) is static/decorative; silent empty fallback if `anatomy_library.json` missing. |
| 3 | `SimulationAgent` (`simulation_agent.py`) | Captures action coords & computes synthetic force vector | `action` dict | `sim_capture` dict | Hardcoded force vectors; `collision_detected` is simply `action_type == "incision"`. |
| 4 | `RiskAnalysisAgent` (`risk_agent.py`) | Mathematical distance-based risk scoring | `action`, `anatomy_model`, `patient_profile` | `risk_result` dict | **Not ML** (despite docstring `"Simulated MLP"`); ignores `risk_models.json`; lacks `NaN`/`Inf` guard. |
| 5 | `ComplianceGuardrailAgent` (`compliance_agent.py`) | Priority-ordered rule evaluation (`BLOCKED`/`FLAGGED`/`ADVISORY`/`APPROVED`) | `risk_result` | `compliance_result` dict | Hardcoded thresholds in `_r001`–`_r007`; **fails open (`APPROVED`)** if `compliance_rules.json` is missing. |
| 6 | `ExplainabilityAgent` (`explainability_agent.py`) | Synthesizes template-based explanations & alternatives | `action`, `risk_result`, `compliance_result`, `patient_profile` | `explanation` dict | Missing `action_summary` & mismatched `structure_analysis` keys vs. `ExplanationPanel.jsx`. |
| 7 | `AuditAgent` (`audit_agent.py`) | Formats structured audit entry & session summary | All prior results + `session_id` | `audit_entry` dict | Persisted via `save_audit_entry()` using `INSERT OR REPLACE` (not append-only). |

---

## 7. Risk-Engine Assessment

`RiskAnalysisAgent.analyze()` (`backend/agents/risk_agent.py:70-158`) is a **pure mathematical distance-and-weight model**, not a trained machine-learning model:
1. Euclidean distance $d = \sqrt{(x-c_x)^2 + (y-c_y)^2 + (z-c_z)^2}$ to each zone center, with proximity ratio $p = d / r_{\text{adj}}$. Zones with $p > 1.5$ are ignored.
2. Gaussian-like proximity decay: $\text{prox\_feat} = \exp(-0.5 p^2)$ (or `1.0` if $p=0$).
3. Linear combination: $\text{raw} = 0.65 \cdot \text{prox\_feat} + 0.20 \cdot w_{\text{crit}} + 0.15 \cdot \min(\text{baseline}, 0.12)$.
4. Logistic squashing: $\text{weighted} = (1 + \exp(-10(\text{raw} - 0.5)))^{-1}$, then $\text{zone\_contrib} = \min(1.0, \text{weighted} \cdot w_{\text{crit}})$.
5. Total risk = $\min(1.0, \max(\text{zone\_contrib}) + 0.08 \sum_{\text{non-max}} \text{zone\_contrib})$, or `baseline_contribution` if no zones are within $1.5r$.
6. Component risks (`bleeding_risk`, `nerve_damage_risk`, `complication_probability`) are linear combinations of top vascular/neural contributions and patient comorbidity/age factors.

---

## 8. Database Assessment

- **Engine:** `aiosqlite` (`surgisim.db`) with raw SQL (`backend/core/database.py`), **not** SQLAlchemy.
- **Tables:** `users`, `sessions` (entire `SimulationState` serialized as a single JSON TEXT blob), `audit_entries` (`INSERT OR REPLACE`).
- **Concurrency & Reliability Gaps:**
  - Opens and closes a new SQLite connection per query without `WAL` mode or `busy_timeout`.
  - No atomic read-modify-write locking across requests/workers on `sessions` JSON blobs (race condition under concurrent actions for the same `session_id`).
  - `SQLiteSessionStore.delete()` is unimplemented (`pass`).
  - No schema migration tool (e.g., Alembic).
  - **PostgreSQL Readiness:** Required for multi-worker/production deployments with normalized tables, row-level/optimistic locking, and append-only audit triggers/constraints.

---

## 9. Security Findings

| ID | Severity | Affected File & Line | Evidence | Impact | Remediation |
|---|---|---|---|---|---|
| SEC-001 | **CRITICAL** | `frontend/src/App.jsx:36-37`, `backend/core/seeding.py:13` | Hardcoded fallback `'admin'` / `'surgisim_admin'` in frontend & backend seeding. | Any visitor auto-authenticates as `admin`. | Remove frontend auto-login; require explicit bootstrap secret & login UI. |
| SEC-002 | **CRITICAL** | `backend/core/security.py:9-13` | Static fallback `JWT_SECRET` when `ENV != "production"`. | Token forgery if `ENV=production` is omitted. | Require `JWT_SECRET` at startup in all non-test modes. |
| SEC-003 | **HIGH** | `backend/main.py:166-220` | `/v1/patient/load`, `/v1/audit-log`, `/v1/reset` have no `Depends(get_current_user)`; `/v1/simulate` and `/v1/report` lack session ownership checks. | Unauthorized state modification, data exposure, and cross-session tampering. | Enforce authentication and RBAC/session ownership on all session/patient endpoints. |
| SEC-004 | **HIGH** | `backend/agents/compliance_agent.py:29-38, 125-133` | Missing `compliance_rules.json` results in empty `_rules` and `CR-DEFAULT` (`APPROVED`). | Safety guardrails silently bypassed (fail-open). | Fail startup/action closed if policy file is missing or invalid. |
| SEC-005 | **MEDIUM** | `backend/main.py:194-196` | `HTTPException(status_code=500, detail=str(e))` leaks raw exception details to clients. | Information disclosure. | Return generic error with `request_id`; log details server-side. |
| SEC-006 | **MEDIUM** | `backend/middleware/rate_limit.py:15-17, 39-44` | Trusts `X-Forwarded-For` unconditionally; only limits `/simulate` & `/v1/simulate` (not `/v1/token`); in-memory only. | IP spoofing bypasses rate limit; `/v1/token` vulnerable to brute force. | Rate-limit `/v1/token`; only trust proxy headers from configured trusted proxies. |
| SEC-007 | **LOW** | `frontend/src/utils/api.js:14` | JWT stored in `localStorage`. | Vulnerable to XSS token theft. | Consider `HttpOnly` cookies or short-lived tokens with CSP hardening. |

*(Note: SQL injection risk is currently low because `database.py` uses parameterized `?` queries.)*

---

## 10. Backend & Frontend Test Results & Application Verification

See [BASELINE_TEST_RESULTS.md](BASELINE_TEST_RESULTS.md) for full details:
- **Backend:** `pip install -r backend/requirements-dev.txt` **FAILED** on Python 3.14.2 (`pydantic-core==2.18.2`). Standalone `pytest` run on `tests/`: **36 passed, 10 failed, 36 skipped (`test_api.py`), 48 warnings**.
- **Frontend:** `npm ci` **PASSED**; `npm run build` **PASSED** (`dist/` built in 10.57s). No lint or test scripts exist.
- **Full Application Runtime Verification:** **BLOCKED** (backend cannot run on Python 3.14.2 with pinned `requirements.txt`, and `docker compose` is unavailable).

---

## 11. Docker Assessment

- `backend/Dockerfile`: Clean non-root `appuser`, `python:3.12-slim`, single worker (`--workers 1`). Does not install `curl`.
- `frontend/Dockerfile`: Multi-stage `node:20-alpine` -> `nginx:alpine` SPA config.
- `docker-compose.yml`: **Broken healthcheck** (`curl -f http://localhost:8000/health` fails because `curl` is absent and `/health` does not exist; `/v1/health` is the actual route). `docker compose` CLI was not available in the host environment.

---

## 12. QNX 8.0 Environment Assessment

| Item | Expected role | Actual availability | Version / status |
|---|---|---|---|
| `QNX_HOST` / `QNX_TARGET` / `QNX_CONFIGURATION` | QNX SDP 8.0 environment variables | **NOT SET** | Empty |
| `qcc` / `q++` | QNX C/C++ cross-compilers | **NOT FOUND** | Not installed |
| `make` | Build automation | **NOT FOUND** | Not installed |
| `mkqnximage` | QNX target IFS/disk image builder | **NOT FOUND** | Not installed |
| `qemu-system-x86_64` | x86_64 target emulator | **NOT FOUND** | Not installed |

**Overall QNX Environment Outcome:** **NOT INSTALLED** (Phase 2 must provision QNX SDP 8.0 and QEMU x86_64).

---

## 13. QNX Integration Feasibility

- **Remain in Python (Host/Application & Analytical Layer):**
  - User authentication, RBAC, session management, PostgreSQL/SQLite persistence.
  - Patient normalization (`InputAgent`), synthetic anatomical model generation (`AnatomyAgent`), mathematical risk scoring (`RiskAnalysisAgent`), explainability (`ExplainabilityAgent`), audit aggregation (`AuditAgent`), and REST API.
- **Move/Implement Natively on QNX 8.0 (Real-Time Safety Supervision Layer):**
  - Native Command Gateway (receives host action proposals over authenticated boundary, validates framing/schema).
  - Independent Deterministic Safety Supervisor (evaluates action coordinates against versioned safety policies and anatomical zones, returning `ALLOW` / `FLAG` / `BLOCK`).
  - Native QNX IPC (`ChannelCreate`, `ConnectAttach`, `MsgSend`, `MsgReceive`, `MsgReply`), POSIX real-time scheduling (`SCHED_FIFO`), `CLOCK_MONOTONIC` deadline & watchdog monitoring, and structured safety-event logging.
- **Constraints:** QNX SDP 8.0 requires valid licensing and host/QEMU setup (Phase 2). Host-to-QNX boundary must be fail-closed: any timeout, disconnect, or malformed response from QNX must prevent action approval.

---

## 14. Reuse / Refactor / Rebuild Recommendations & Priorities

- **Reuse:** React 18 + Vite + Three.js (`@react-three/fiber`) shell, FastAPI `/v1/*` structure, `RequestIDMiddleware`, `JSONFormatter` logging, synthetic JSON data concepts.
- **Refactor:**
  1. **Security & Config:** Externalize all config/secrets via Pydantic `BaseSettings`; remove hardcoded admin credentials and `JWT_SECRET` fallback; protect all endpoints.
  2. **7-Agent Pipeline:** Load `risk_models.json` in `RiskAnalysisAgent`, add `NaN`/`Inf` guard, fix `ExplainabilityAgent` <-> `ExplanationPanel` contract, make `ComplianceGuardrailAgent` fail-closed.
  3. **Database & Tests:** Normalize DB schema (append-only audit log), fix `test_all.py` async calls & `test_api.py` contracts, upgrade `pydantic` compatibility for Python 3.12/3.14.
  4. **3D Viewer:** Drive `OrganViewer.jsx` geometry and zone radii from backend `anatomy_model`.
- **Newly Build:** QNX 8.0 native safety supervisor, IPC/watchdog/deadline subsystem, FastAPI-to-QNX fail-closed bridge, decision arbitration engine, and QNX status/telemetry UI.
