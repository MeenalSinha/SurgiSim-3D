# Configuration Specification — SurgiSim-RT

**Project:** SurgiSim-RT  
**Date:** 2026-12-10  
**Rule:** Zero hardcoded operational configuration or production secrets. All settings are validated at startup via Pydantic `BaseSettings` (Host) and strict JSON/CLI validators (QNX). Missing or invalid mandatory settings halt startup immediately.

---

## Configuration Parameter Registry

| Category | Name | Type | Validation | Source | Mandatory | Safe Behavior When Absent | Restart Required |
|---|---|---|---|---|---|---|---|
| **Application** | `APP_ENV` | `Literal["development","staging","production","test"]` | Enum | Env var | Yes | Halt startup | Yes |
| **Application** | `LOG_LEVEL` | `Literal["DEBUG","INFO","WARN","ERROR"]` | Enum | Env var | No (default `INFO` in `Settings` schema) | Halt if invalid | Yes |
| **Backend** | `API_HOST` / `API_PORT` | `str` / `int` | Port `1..65535` | Env var | Yes | Halt startup | Yes |
| **Backend** | `CORS_ORIGINS` | `list[AnyHttpUrl]` | Valid URLs, no `*` in prod | Env var | Yes | Halt startup | Yes |
| **Backend** | `DATABASE_URL` | `str` | Valid `postgresql+asyncpg://` or `sqlite+aiosqlite://` | Env var | Yes | Halt startup | Yes |
| **Backend** | `RATE_LIMIT_SIMULATE_PER_MIN` | `int` | `>= 1` | Env var | Yes | Halt startup | Yes |
| **Backend** | `RATE_LIMIT_LOGIN_PER_MIN` | `int` | `>= 1` | Env var | Yes | Halt startup | Yes |
| **Security** | `JWT_SECRET` | `SecretStr` | `len >= 32` | Env var / Secret file | **Yes** | **Halt startup (no fallback)** | Yes |
| **Security** | `JWT_ALGORITHM` | `Literal["HS256","RS256","EdDSA"]` | Enum | Env var | Yes | Halt startup | Yes |
| **Security** | `ACCESS_TOKEN_EXPIRE_MINUTES` | `int` | `1..1440` | Env var | Yes | Halt startup | Yes |
| **Security** | `BOOTSTRAP_ADMIN_PASSWORD` | `SecretStr` | `len >= 12` | Env var / Secret file | Only on first empty-DB init | Refuse admin seed if absent | N/A |
| **Anatomy / Risk / Safety** | `ANATOMY_LIBRARY_PATH` | `FilePath` | Exists + JSON schema valid | Env var + JSON | Yes | **Halt startup** | Yes |
| **Anatomy / Risk / Safety** | `CLINICAL_GUIDELINES_PATH` | `FilePath` | Exists + JSON schema valid | Env var + JSON | Yes | **Halt startup** | Yes |
| **Anatomy / Risk / Safety** | `RISK_MODEL_CONFIG_PATH` | `FilePath` | Exists + weights sum/bounds valid | Env var + JSON | Yes | **Halt startup** | Yes |
| **Anatomy / Risk / Safety** | `SAFETY_POLICY_BUNDLE_PATH` | `FilePath` | Exists + non-empty + schema valid | Env var + JSON | **Yes** | **Halt startup (never fail open)** | Yes (or versioned reload) |
| **Integration** | `QNX_GATEWAY_HOST` / `QNX_GATEWAY_PORT` | `str` / `int` | Host non-empty, port `1..65535` | Env var | Yes | Bridge marks QNX unavailable (`FAIL_CLOSED`) | Yes |
| **Integration** | `QNX_REQUEST_TIMEOUT_MS` | `int` | `10..10000` | Env var | Yes | Halt startup | Yes |
| **Integration** | `QNX_MAX_MESSAGE_BYTES` | `int` | `256..65536` | Env var | Yes | Halt startup | Yes |
| **Integration** | `QNX_IPC_HMAC_KEY` | `SecretStr` | `len >= 32` | Env var / Secret file | **Yes** | **Halt startup** | Yes |
| **QNX Native** | `QNX_SCHED_POLICY` / `QNX_SUPERVISOR_PRIO` / `QNX_MONITOR_PRIO` | `str` / `int` / `int` | `P_MONITOR > P_SUPERVISOR > P_GATEWAY` | QNX config / CLI | Yes | QNX process exits non-zero | Yes |
| **QNX Native** | `QNX_DECISION_DEADLINE_NS` | `uint64` | `> 0` | QNX JSON (`decision_deadline_ns`) | Yes | QNX process exits non-zero | Yes |
| **QNX Native** | `QNX_WATCHDOG_INTERVAL_MS` | `uint32` | `> 0` | QNX JSON (`watchdog_interval_ms`) | Yes | QNX process exits non-zero | Yes |
| **QNX Native** | `consecutive_miss_threshold` | `uint32` | `>= 1` | QNX JSON (`qnx_runtime`) | Yes | QNX process exits non-zero | Yes |
| **QNX Native** | `missed_heartbeat_threshold` | `uint32` | `>= 1` | QNX JSON (`qnx_runtime`) | Yes | QNX process exits non-zero | Yes |
| **QNX Native** | `recovery_required_checks` | `uint32` | `>= 1` | QNX JSON (`qnx_runtime`) | Yes | QNX process exits non-zero | Yes |
| **QNX Native** | `monitor_supervision_required` | `bool` | Strict JSON boolean | QNX JSON (`qnx_runtime`) | Yes | QNX process exits non-zero | Yes |
| **QNX Native** | `allow_ipc_shutdown` | `bool` | Strict JSON boolean (`false` in example) | QNX JSON (`qnx_runtime`) | Yes | QNX process exits non-zero; rejects `SHUTDOWN_REQUEST` if `false` | Yes |
| **QNX Native** | `event_ring_capacity` | `uint32` | `1..SURGISIM_EVENT_RING_MAX` | QNX JSON (`qnx_runtime`) | Yes | QNX process exits non-zero | Yes |
| **QNX Native** | `histogram_buckets_ns` | `uint64[]` | `1..16` items, strictly ascending `> 0` | QNX JSON (`qnx_runtime`) | Yes | QNX process exits non-zero | Yes |
| **Frontend** | `VITE_API_URL` | `str` | Valid URL or `/api` | Build/runtime env | Yes | Fail build / show config error | Build/Reload |
