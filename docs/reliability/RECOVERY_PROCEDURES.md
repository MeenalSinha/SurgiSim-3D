# Recovery Procedures (Phase 16)

1. **QNX Gateway / Supervisor Outage:** Bridge enters fail-closed mode; no simulated actions are approved. Once QNX health returns `HEALTHY` with matching `policy_version` and `policy_sha256`, subsequent proposals resume normal deterministic evaluation.
2. **Watchdog Fault Latch:** C11 `surgisim_safety_engine` inhibits all approvals while `fault_inhibited == true` or monitor heartbeat is missing/stale. Clearing requires explicit recovery threshold satisfaction.
3. **Backend Restart Replay Continuity:** FastAPI lifespan and `/v1/simulate` seed `ReplayCache` high-water marks from `proposed_actions` in SQLite/PostgreSQL so sequence monotonicity survives restarts.
4. **Database Outage / Crash:** SQLite/PostgreSQL transactions roll back atomically on error (`503`), preventing partial action persistence without audit records.
