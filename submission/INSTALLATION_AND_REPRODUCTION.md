# Installation & Reproduction

1. **Clone & Configure:**
   ```bash
   cp .env.example .env
   # Populate POSTGRES_PASSWORD, JWT_SECRET (>=32 chars), BOOTSTRAP_ADMIN_PASSWORD
   ```
2. **Docker Compose Stack:**
   ```bash
   docker compose config -q
   docker compose up -d --build
   ```
   Open `http://localhost:8080` (Nginx proxies `/api/` to FastAPI `:8000`).
3. **Run Verification Suites Locally:**
   - Backend + Integration: `cd backend && pytest -q`
   - Fault Injection: `pytest tests/fault_injection/scenarios -v`
   - Frontend: `cd frontend && npm ci && npm run lint && npm run test && npm run build`
   - Native QNX (Licensed QNX SDP 8.0 host): `cmake -S qnx -B qnx/build-qnx -DCMAKE_SYSTEM_NAME=QNX -DCMAKE_C_COMPILER=qcc && cmake --build qnx/build-qnx && ./qnx/scripts/qemu/start_qemu.sh`
