# Phases 18–20 Configuration Audit

1. **Secrets & Credentials:** Zero hardcoded secrets, admin passwords, JWT fallbacks, or private keys in source. `.env.example` documents every `Settings` field without real secrets.
2. **Benchmark Key Isolation:** `benchmarks/common/benchmark_config.py` uses `_ephemeral_bench_hmac_key()` generating a random per-run 32-byte key for `QNX_TEST_DOUBLE` only.
3. **Version Alignment:** `backend/main.py` (`2.2.0`), `frontend/package.json` (`2.2.0`), `frontend/vite.config.js` (`__APP_VERSION__ = '2.2.0'`), `CHANGELOG.md` (`2.2.0`).
4. **Docker & CI Config:** `docker-compose.yml` uses `DATABASE_URL`, `POSTGRES_*`, `JWT_SECRET`, `BOOTSTRAP_ADMIN_*`, `TRUST_PROXY_HEADERS`; `.github/workflows/ci.yml` uses `SURGISIM_PG_TEST_URL` for CI PostgreSQL 17 testing.
5. **Owner Decision Required:** Root `LICENSE` file intentionally omitted pending project-owner selection.
