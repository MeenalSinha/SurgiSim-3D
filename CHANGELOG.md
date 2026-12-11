# Changelog

All notable changes to the SurgiSim-3D project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [2.2.0] - 2026-12-11 (SurgiSim-RT Phases 15–20)

### Added
- **Phase 18 Deployment & CI/CD**:
  - Updated `docker-compose.yml` (`postgres:17.2-alpine`, `migrate`, `backend`, `frontend` Nginx `/api/` reverse proxy), hardened Dockerfiles, `.dockerignore`s, `.env.example`, QEMU `start_qemu.{sh,ps1}` & `stop_qemu.{sh,ps1}`, and 5 GitHub Actions workflows (`.github/workflows/{ci,security,container-build,qnx-native,release}.yml`).
- **Phase 19 Documentation, Security Audit & Release**:
  - Unified `2.2.0` versioning across `backend/main.py`, `frontend/package.json`, and `frontend/vite.config.js`.
  - Updated `docs/API.md` (`/v1/*` routes), `docs/DEPLOYMENT.md`, `docs/SETUP.md`, CycloneDX 1.5 SBOMs (`docs/release/sbom_*.cdx.json`), `docs/release/*`, and `docs/audits/PHASE_18_TO_20_*`.
- **Phase 20 QNX Hackathon Submission**:
  - Created `submission/` package (`README_SUBMISSION.md`, 5 Mermaid diagrams, UI screenshots, raw benchmark data, demo script, silent video storyboard, 14-slide outline, submission checklist).
- **Phase 15 Comprehensive Testing**:
  - `backend/tests/integration/` (7 full-stack integration suites with `QnxTestDoubleServer` / `QNX_TEST_DOUBLE`).
  - `frontend/e2e/` Playwright Chromium 160 browser E2E suite (`auth`, `sessions`, `simulation`, `qnx-safety`, `audit`, `failure-states`) with isolated launcher `run_e2e_backend.py`.
- **Phase 16 Fault Injection & Reliability**:
  - `tests/fault_injection/` framework and all 15 scenarios matching `FAILURE_MODES_AND_RECOVERY.md`.
- **Phase 17 Performance Benchmarking**:
  - `benchmarks/qnx/benchmark_safety_engine.c`, `benchmarks/bridge/benchmark_tcp_roundtrip.py`, `benchmarks/backend/benchmark_end_to_end.py`, `benchmarks/load/benchmark_concurrency.py`, and raw JSON/CSV results in `benchmarks/results/host/`.

### Fixed
- `backend/agents/input_agent.py`, `anatomy_agent.py`, `orchestrator.py`: Resolved CWD-relative `data/` loading failure when launched outside `backend/`.
- `backend/db/engine.py`: Added per-event-loop `asyncio.Lock` around SQLite `DatabaseManager.session()` to prevent `SQLITE_BUSY` deadlocks.
- `backend/agents/orchestrator.py`: Scoped `action_id` per `session_id` to fix cross-session `proposed_actions.id` `IntegrityError` (`503`) under concurrent multi-session load.
- `frontend/vitest.config.js`: Excluded `e2e/` from Vitest discovery.

## [2.1.0-alpha] - 2026-12-10 (SurgiSim-RT Phases 12–14)

### Added
- **Phase 12 Security & Access Control**:
  - RBAC permission matrix (`admin`, `researcher`, `auditor`) via `backend/core/rbac.py` and `require_permission(...)`.
  - `GET /v1/auth/me`, `/v1/admin/users` user creation & status toggle, and active-account verification (`403` when deactivated).
  - Route-specific sliding-window rate limiting (`/v1/token`, `/v1/simulate`, `/v1/report`) with `Retry-After` and `TRUST_PROXY_HEADERS=False`.
  - HTTP security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Cache-Control`, `Content-Security-Policy`).
  - Persistent replay high-water mark seeding (`P911-007`) from `simulation_actions` on startup.
  - Native QNX IPC peer authentication (`P58-004`) via `_msg_info.pid` + `ConnectClientInfo` UID verification in `qnx_ipc.c` and `qnx_supervisor/main.c`.
- **Phase 13 Frontend & 3D Visualization Upgrade**:
  - `LoginView.jsx`, `SessionManager.jsx`, `QnxSafetyBanner.jsx`, `frontend/src/utils/geometry.js` (`1:1` risk-radius parity `TD-006`).
  - Dynamic `/v1/organs` selector, correlation-linked `AuditLog.jsx`, and Vitest 2.1.9 + React Testing Library + ESLint 8 test/lint toolchain.
- **Phase 14 Auditability & Observability**:
  - End-to-end `correlation_id` propagation across HTTP, Seven-Agent pipeline, QNX bridge, and SQL tables.
  - Alembic migration `0002_system_events.py` (`SystemEventModel`, `SystemEventRepository`, `GET /v1/system-events`).
  - `GET /v1/audit/reconstruct/{correlation_id}` trace reconstruction endpoint.
  - Durable DB-reconstructed `GET /v1/report` (`TD-012`) and deep `/v1/health` probe returning `503` on DB outage (`TD-013`).

### Removed / Fixed
- Removed hardcoded fallback admin password (`"surgisim_admin"`, `TD-001`) and static JWT fallback secret (`TD-002`).
- Removed frontend auto-login and embedded admin credentials from `frontend/src/App.jsx`.

## [2.0.0-alpha] - 2026-12-10 (SurgiSim-RT Phases 2–11)

### Added
- **Native QNX 8.0 Subsystem (`qnx/`)**: Modular C11 safety supervisor, gateway, and monitor (`qnx_supervisor`, `qnx_gateway`, `qnx_monitor`), native IPC wrappers, deterministic policy SHA-256 engine, `SCHED_FIFO` deadline tracker, watchdog fault latching, and telemetry ring/histograms (host-verified; native `qcc`/QEMU blocked pending SDK).
- **Phase 9 FastAPI–QNX Bridge (`backend/qnx_bridge/`, `backend/core/arbitrator.py`)**: Async TCP `SRT1` binary framing, constant-time HMAC-SHA256, bounded replay cache, and fail-closed `DecisionArbitrator`.
- **Phase 10 Agent Refactoring (`backend/core/config.py`, `backend/agents/`)**: Centralized `BaseSettings`, validated `risk_models.json`, `NaN`/`Inf` rejection, fail-closed `ComplianceGuardrailAgent`, and `ExplanationContract` schema parity with `ExplanationPanel.jsx`.
- **Phase 11 Database & Session Architecture (`backend/db/`, `backend/services/`, `backend/alembic/`)**: SQLAlchemy 2.x async normalized ORM, Alembic migrations, SQLite WAL + append-only `audit_events` triggers, PostgreSQL `asyncpg` support, session ownership enforcement, and safe legacy SQLite migration with quarantine.

## [1.0.0] - 2026-04-10

### Added
- **Productionization Overhaul**: Replaced all mock/hardcoded data logic with real multi-agent pipeline processing.
- **Persistent Storage**: Migrated session and audit state to `aiosqlite` with persistent database schema.
- **Security**: Implemented JWT-based authentication for sensitive endpoints.
- **Rate Limiting**: Added `RateLimitMiddleware` (60 req/min) for simulation stability.
- **Structured Logging**: Implemented system-wide JSON logging with `X-Request-ID` tracing.
- **Documentation**: Fully revamped all `.md` files including API, Architecture, and Setup guides.
- **Lifecycle Management**: Added FastAPI lifespan events for database seeding and pre-warming demo sessions.

### Changed
- Refactored `AgentOrchestrator` to be fully asynchronous and session-aware.
- Updated Frontend styles to high-precision "Medical Dark Mode" aesthetic.
- Standardized API endpoints under the `/v1` prefix.

### Fixed
- Resolved race conditions in the `SimulationState` during concurrent user actions.
- Fixed 3D coordinate mapping errors in the `AnatomyAgent`.
- Standardized API/Frontend communication on Port 8000, eliminating dev-mode mismatches.
- Removed hardcoded 'admin' credentials from frontend initialization.
- Fixed `RuntimeWarning` by ensuring all agent operations and demo pre-warming tasks are awaited.

---

## [0.5.0] - 2026-03-15

### Added
- Initial 7-Agent prototype with in-memory state.
- Three.js organ viewer for Liver.
- Basic Risk Analysis and Compliance rules.

---

## [0.1.0] - 2026-02-01
- Project initialized.
