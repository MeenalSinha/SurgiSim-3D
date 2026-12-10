# Database Architecture — SurgiSim-RT

**Project:** SurgiSim-RT  
**Date:** 2026-12-10  
**Evaluated Options:**
- **PostgreSQL 16 (Recommended for Production / Multi-Worker):** Full ACID transactions, `JSONB` indexing, row-level locking, native `TIMESTAMPTZ`, append-only triggers/permissions, and multi-worker `asyncpg` pooling.
- **SQLite with WAL Mode (`aiosqlite`, Recommended for Single-Node Local Dev):** Zero-dependency local development using `PRAGMA journal_mode=WAL`, `PRAGMA foreign_keys=ON`, and `PRAGMA busy_timeout=5000`. Not recommended for multi-worker production.
- **Redis (Optional / Deferred):** Not required for Phase 2–11; PostgreSQL handles session state reliably without introducing a third datastore. Re-evaluate only if sub-millisecond cross-worker rate-limiting is needed.

---

## 1. Logical Entity-Relationship Model

```mermaid
erDiagram
    USERS ||--o{ SIMULATION_SESSIONS : owns
    SIMULATION_SESSIONS ||--o{ PROPOSED_ACTIONS : contains
    PROPOSED_ACTIONS ||--|| ANALYTICAL_ASSESSMENTS : produces
    PROPOSED_ACTIONS ||--o| QNX_DECISIONS : evaluated_by
    PROPOSED_ACTIONS ||--|| FINAL_ARBITRATION_RESULTS : resolves_to
    SIMULATION_SESSIONS ||--o{ AUDIT_EVENTS : logs
    CONFIGURATION_VERSIONS ||--o{ SIMULATION_SESSIONS : governs

    USERS {
        uuid user_id PK
        string username UK
        string password_hash
        string role "admin|researcher|auditor"
        timestamptz created_at
    }
    SIMULATION_SESSIONS {
        uuid session_id PK
        uuid owner_user_id FK
        string patient_profile_id
        string organ
        jsonb anatomy_snapshot
        string status "active|closed|deleted"
        uuid config_version_id FK
        timestamptz updated_at
    }
    PROPOSED_ACTIONS {
        uuid action_id PK
        uuid session_id FK
        int action_number
        string action_type
        float x
        float y
        float z
        timestamptz proposed_at
    }
    ANALYTICAL_ASSESSMENTS {
        uuid assessment_id PK
        uuid action_id FK
        float risk_score
        string risk_level
        string compliance_status
        jsonb details
    }
    QNX_DECISIONS {
        uuid qnx_decision_id PK
        uuid action_id FK
        string decision_status "ALLOW|FLAG|BLOCK|UNAVAILABLE"
        bigint processing_duration_ns
        boolean deadline_met
        string policy_sha256
        jsonb rule_ids
    }
    FINAL_ARBITRATION_RESULTS {
        uuid arbitration_id PK
        uuid action_id FK
        string final_decision "APPROVED|ADVISORY|FLAGGED|BLOCKED|FAIL_CLOSED"
        boolean can_proceed
        string reason
    }
    AUDIT_EVENTS {
        uuid event_id PK
        uuid session_id FK
        uuid action_id FK
        string correlation_id
        string event_type
        jsonb payload
        timestamptz created_at
    }
    SYSTEM_EVENTS {
        uuid sys_event_id PK
        string source "backend|qnx_gateway|qnx_supervisor|qnx_monitor"
        string severity
        jsonb details
        timestamptz created_at
    }
    CONFIGURATION_VERSIONS {
        uuid config_version_id PK
        string policy_version
        string policy_sha256
        string risk_model_version
        timestamptz activated_at
    }
```

---

## 2. Transaction Boundaries, Concurrency & Append-Only Audit

- **Action Transaction:** `PROPOSED_ACTIONS`, `ANALYTICAL_ASSESSMENTS`, `QNX_DECISIONS`, `FINAL_ARBITRATION_RESULTS`, and `AUDIT_EVENTS` are committed in a **single atomic DB transaction** before returning the HTTP response. If DB commit fails, the endpoint returns `503` (fail closed).
- **Session Concurrency:** Replace Phase 0's whole-blob `INSERT OR REPLACE` with `SELECT ... FOR UPDATE` (PostgreSQL) or optimistic `version` column locking so concurrent actions on the same session never overwrite each other.
- **Append-Only Audit Table:** `AUDIT_EVENTS` and `SYSTEM_EVENTS` are strictly `INSERT`-only. In PostgreSQL, revoke `UPDATE`/`DELETE` on `audit_entries` for the application DB role and enforce via trigger.
- **Migrations & Backups:** Managed via **Alembic** (SQLAlchemy 2.x async core/ORM); automated `pg_dump` / WAL archiving for production PostgreSQL.


---

## Phase 14 Schema Extensions
- **Migration `0002_system_events.py` (`SystemEventModel`):** Adds `system_events` (`id`, `correlation_id`, `session_id`, `actor_username`, `category`, `severity`, `event_name`, `details_json`, `created_at`) for structured security/lifecycle/simulation telemetry.
- **Durable Reports (`SessionService.generate_durable_report`):** `/v1/report` queries `SessionModel`, `SimulationActionModel`, and `AuditEventModel` directly from SQL, surviving restarts.
- **Replay High-Water Marks (`SimulationActionRepository.get_action_high_water_marks`):** Seeds `ReplayProtectionCache` from persisted `MAX(qnx_sequence)` per session at startup.
