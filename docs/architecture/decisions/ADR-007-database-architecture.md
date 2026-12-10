# ADR-007: Database Architecture (PostgreSQL 16 Prod + SQLite WAL Dev)

**Status:** ACCEPTED  
**Context:** Phase 0 `aiosqlite` stores `SimulationState` as a single JSON blob with `INSERT OR REPLACE` audit entries, no WAL mode, and no migrations.  
**Problem:** Support concurrent multi-user sessions and immutable audit trails.  
**Alternatives:** (1) Keep raw `aiosqlite` JSON blobs; (2) PostgreSQL 16 (prod) + SQLite WAL (local dev) via SQLAlchemy 2.x + Alembic; (3) Add Redis immediately.  
**Selected Approach:** Normalized relational schema via SQLAlchemy 2.x async + Alembic, targeting PostgreSQL 16 in production/Docker and SQLite WAL for single-node local dev. Defer Redis unless needed.  
**Reasons:** Fixes concurrency locking, enables append-only audit enforcement, and supports migrations without unnecessary Redis operational overhead.  
**Consequences & Risks:** Requires schema migration of existing `surgisim.db` prototype data (none critical, synthetic only).  
**Verification:** Phase 11 migration, concurrency, and append-only tests.
