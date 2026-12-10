# Audit & System Event Schema (Phase 14)

## Append-Only `audit_events` Table
- `id`, `session_id`, `correlation_id`, `event_type`, `actor`, `payload_json`, `created_at`
- Protected by SQLite/PostgreSQL triggers preventing `UPDATE` and `DELETE` (`backend/alembic/versions/0001_initial_schema.py`).

## Structured `system_events` Table (`0002_system_events.py`)
- `id` (PK)
- `correlation_id` (indexed string, nullable)
- `session_id` (indexed string, nullable)
- `actor_username` (indexed string, nullable)
- `category` (`auth`, `rbac`, `simulation`, `qnx_bridge`, `session`, `system`)
- `severity` (`INFO`, `WARNING`, `ERROR`, `CRITICAL`)
- `event_name` (e.g., `login_success`, `login_failed`, `permission_denied`, `simulation_completed`)
- `details_json` (JSON object)
- `created_at` (UTC timestamp)
- Queryable via `GET /v1/system-events` (requires `system:events_read` permission — `admin` or `auditor`).
