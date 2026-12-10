# Changelog

All notable changes to the SurgiSim-3D project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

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
