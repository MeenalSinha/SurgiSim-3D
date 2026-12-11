# Environment Configuration

All backend settings are validated at startup by `Settings` in [config.py](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/backend/core/config.py). Missing mandatory secrets (`JWT_SECRET`, `BOOTSTRAP_ADMIN_PASSWORD`, `QNX_IPC_HMAC_KEY` when bridge enabled) fail startup explicitly.

See [.env.example](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/.env.example) for the complete list of supported variables (`APP_ENV`, `DATABASE_URL`, `JWT_*`, `BOOTSTRAP_ADMIN_*`, `QNX_*`, `RATE_LIMIT_*`, `TRUST_PROXY_HEADERS`, `VITE_API_URL`).
