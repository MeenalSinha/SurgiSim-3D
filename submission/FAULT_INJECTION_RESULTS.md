# Fault-Injection Results (`v2.2.0`)

`pytest tests/fault_injection/scenarios -v` -> **15 passed** on host (`QNX_TEST_DOUBLE`, C11 engine, SQLite):

| Failure | Detection | Safety Result | Recovery | Verification Tier |
|---|---|---|---|---|
| 1. Supervisor crash | Connection refused / EOF | `FAIL_CLOSED` | Resumes after healthy probe | Host `QNX_TEST_DOUBLE` |
| 2. Gateway crash | TCP disconnect | `FAIL_CLOSED` | Reconnects after restart | Host `QNX_TEST_DOUBLE` |
| 3. Native IPC failure | `SURGISIM_ERR_NOT_READY` | No false `ALLOW` | Awaits QNX IPC ready | Host stub (`QNX` **BLOCKED**) |
| 4. Network disconnect | Mid-frame EOF | `FAIL_CLOSED` | Clean reconnect | Host `QNX_TEST_DOUBLE` |
| 5. Delayed response | Request timeout exceeded | `FAIL_CLOSED` | Resumes within timeout | Host `QNX_TEST_DOUBLE` |
| 6. Corrupted message | Bad magic / HMAC mismatch | `FAIL_CLOSED` | Rejects tampered frame | Host `QNX_TEST_DOUBLE` |
| 7. Replay attack | Duplicate ID / stale seq | Rejected | Monotonic seq enforced | Host `QNX_TEST_DOUBLE` |
| 8. Stale response | Timestamp/request mismatch | `FAIL_CLOSED` | Discards stale frame | Host `QNX_TEST_DOUBLE` |
| 9. Watchdog timeout | C11 fault latch active | `BLOCK` / `FAIL_CLOSED` | Requires threshold reset | Host C11 + Arbitrator |
| 10. Deadline violation | `eval_duration > deadline` | `DEADLINE_EXCEEDED_FAIL_CLOSED` | Logged & blocked | Host C11 + Bridge |
| 11. Backend crash | Mid-tx exception | Rollback, no orphans | Clean restart | Host SQLite |
| 12. Database outage | DB connection failure | HTTP `503` (no approval) | Resumes on DB recovery | Host SQLite |
| 13. Frontend disconnect | Client abort | Persisted backend state | Reconstructible report | Host FastAPI |
| 14. Invalid configuration | Missing rules / bad settings | Fails closed | Valid config required | Host Python |
| 15. Policy mismatch | `policy_sha256` / version diff | `FAIL_CLOSED` | Resumes on matching hash | Host `QNX_TEST_DOUBLE` |
