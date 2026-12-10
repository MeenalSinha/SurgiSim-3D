# Session Security & Replay Protection (Phase 12)

## Session Ownership & Isolation
- Every persistent `SessionModel` carries `owner_user_id`.
- `SessionService` (`backend/services/session_service.py`) validates ownership on every read, simulation step, reset, report, and delete operation.
- Researchers accessing another user's session receive HTTP `403 Forbidden`.
- Session IDs are validated and persisted via SQLAlchemy `AsyncSession` (`backend/db/repositories.py`).

## Rate Limiting (`backend/middleware/rate_limit.py`)
- Sliding-window per-client-IP rate limits configured via Pydantic Settings:
  - `RATE_LIMIT_LOGIN_PER_MIN` (default `10`) on `POST /v1/token`
  - `RATE_LIMIT_SIMULATE_PER_MIN` (default `60`) on `POST /v1/simulate`
  - `RATE_LIMIT_REPORT_PER_MIN` (default `30`) on `GET /v1/report`
- Exceeding the limit returns HTTP `429 Too Many Requests` with `Retry-After` header.
- `TRUST_PROXY_HEADERS` defaults to `False` so spoofed `X-Forwarded-For` headers are ignored unless explicitly enabled behind a trusted reverse proxy.

## Persistent Replay High-Water Mark (`P911-007` Resolved)
- `SimulationActionRepository.get_action_high_water_marks()` queries `MAX(qnx_sequence)` per `session_id` from persisted `simulation_actions`.
- During FastAPI startup (`lifespan` in `backend/main.py`), `ReplayProtectionCache.seed_session_sequence(session_id, max_seq)` restores per-session sequence floors so backend restarts cannot accept replayed lower-sequence QNX frames.
