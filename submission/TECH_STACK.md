# Verified Technology Stack (`v2.2.0`)

- **Frontend:** React 18, Vite 5, Three.js, React Three Fiber, Drei, Tailwind CSS, Axios, Vitest, ESLint, Playwright (Chromium 160).
- **Backend:** Python 3.12+ (verified on `3.14.2`), FastAPI, Pydantic v2 & Pydantic Settings, Seven-Agent Orchestrator, SQLAlchemy 2.x async (`aiosqlite`, `asyncpg`), Alembic.
- **Native QNX Subsystem:** C11 (`MSVC 19.50` `/W4 /WX` host-verified; QNX SDP 8.0 `qcc`/QEMU **BLOCKED**), custom `SRT1` binary framing, `HMAC-SHA256`, `SHA-256` canonical policy hashing, `CLOCK_MONOTONIC` deadline tracking, watchdog fault latching, bounded ring-buffer telemetry.
- **Infrastructure & CI/CD:** Docker, Docker Compose (`postgres:17.2-alpine`, `migrate`, `backend`, `frontend` Nginx `1.27-alpine`), GitHub Actions (`.github/workflows/`).
