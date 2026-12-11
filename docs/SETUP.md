# SurgiSim-RT Local Setup Guide (`v2.2.0`)

## Verified Toolchain Requirements

- **Python:** `3.12+` (verified on `3.14.2` Windows / `3.12` CI)
- **Node.js / npm:** `Node 20+` (`v22.19.0` verified)
- **Database:** SQLite (local dev via `sqlite+aiosqlite`) or PostgreSQL `17` (`postgresql+asyncpg`)
- **C11 Host Build:** CMake `3.16+` + MSVC / GCC
- **QNX Native (Optional / Licensed):** QNX SDP `8.0` + QEMU `x86_64`

## Quick Start

1. **Backend:**
   ```bash
   cd backend
   pip install -r requirements.txt
   alembic upgrade head
   uvicorn main:app --host 127.0.0.1 --port 8000
   ```
2. **Frontend:**
   ```bash
   cd frontend
   npm ci --no-audit --no-fund
   npm run dev
   ```
3. **Tests:**
   - Backend + Integration: `cd backend && pytest -q`
   - Fault Injection: `pytest tests/fault_injection/scenarios -v`
   - Frontend: `cd frontend && npm run lint && npm run test && npm run build`
