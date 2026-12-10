# Observability Architecture (Phase 14)

## Pillars Implemented
1. **End-to-End Correlation Tracing:** Every `/v1/simulate` request receives/propagates an `X-Correlation-ID` / `correlation_id` across FastAPI HTTP, the Seven-Agent pipeline, QNX bridge requests, `simulation_actions`, `audit_events`, and `system_events`.
2. **Structured Persistent System Events (`system_events`):** Alembic migration `0002_system_events.py` + `SystemEventModel` + `SystemEventRepository` record security, lifecycle, QNX bridge, and simulation events in SQLite/PostgreSQL.
3. **Deep Readiness Probe (`/v1/health`):** Actively checks database connectivity (`SELECT 1`), database pool health, and QNX bridge readiness; returns HTTP `503 Service Unavailable` when database persistence is unreachable.
4. **Durable Session Reports (`/v1/report`):** Reconstructs complete simulation history, arbitration decisions, risk statistics, and compliance metrics directly from persisted SQL records (`SessionService.generate_durable_report`).
5. **Trace Reconstruction (`GET /v1/audit/reconstruct/{correlation_id}`):** Reassembles all matching `simulation_actions`, `audit_events`, and `system_events` for a single `correlation_id` with session-ownership/RBAC enforcement.
