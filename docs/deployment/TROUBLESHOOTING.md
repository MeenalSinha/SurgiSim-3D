# Deployment Troubleshooting

1. **Docker Compose `POSTGRES_PASSWORD must be set`:** Create `.env` from `.env.example` and set required secrets.
2. **Backend returns `FAIL_CLOSED` / QNX `UNAVAILABLE`:** Verify external QNX gateway is running at `QNX_GATEWAY_HOST:QNX_GATEWAY_PORT` with matching `QNX_IPC_HMAC_KEY` and `QNX_EXPECTED_POLICY_SHA256`.
3. **Docker Desktop pipe not found on Windows:** Ensure Docker Desktop Linux Engine is started before running `docker compose up`.
