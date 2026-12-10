# Durable Report Schema (Phase 14)

Implemented in `SessionService.generate_durable_report()` (`backend/services/session_service.py`) and served at `GET /v1/report`.

## Reconstruction Guarantees (`TD-012` Resolved)
- Reports are reconstructed strictly from persisted `SessionModel`, `SimulationActionModel`, and `AuditEventModel` rows in SQLite/PostgreSQL rather than transient in-memory state.
- Survives backend restarts (`close_db()` -> new `AsyncEngine`) with identical counts and action summaries.
- Enforces session ownership (`owner_user_id` or `session:read_all`).

## Returned Payload Structure
- `session_id`, `owner_user_id`, `patient_id`, `organ`, `generated_at`
- `summary`: `total_actions`, `approved_count`, `flagged_count`, `blocked_count`, `average_risk_score`, `max_risk_score`
- `actions`: ordered list of persisted simulation steps (`step_index`, `correlation_id`, `coordinates`, `action_type`, `risk_score`, `compliance_decision`, `qnx_decision`, `final_decision`, `qnx_policy_sha256`, `created_at`)
- `audit_events_count`: total persisted append-only audit records for the session.
