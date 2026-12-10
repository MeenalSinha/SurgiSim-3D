# Phases 9–11 Configuration Re-Audit — SurgiSim-RT

**Project:** SurgiSim-RT  
**Date:** 2026-12-10

All operational configuration across Phases 9–11 is externalized and strictly validated at startup:

| Component | Configuration Source | Mandatory Validations | Hardcoded Secret / Value Check |
|---|---|---|---|
| **Backend App & Bridge** | `backend/core/config.py` (`Settings(BaseSettings)`) | Validates DB URL scheme, port range `1..65535`, non-empty `qnx_gateway_host`, existence of 6 JSON data files, and requires `jwt_secret` (`>=32`), `qnx_ipc_hmac_key` (`>=32`), and `qnx_expected_policy_sha256` (`64` hex) in `production`/`staging`. | **PASS** (zero hardcoded HMAC/DB secrets in runtime paths). |
| **Risk Model** | `backend/data/risk_models.json` via `load_and_validate_risk_model()` | Finite floats, `(0.0, 1.0]` weights, contiguous non-overlapping thresholds covering `[0.0, >1.0]`. | **PASS** (hardcoded weights/thresholds removed). |
| **Compliance Rules** | `backend/data/compliance_rules.json` via `ComplianceGuardrailAgent` | Non-empty JSON array, valid status enum, unique `rule_id`, valid `_r*` handler; fails closed on any error. | **PASS** (no empty-rule `APPROVED` fallback). |
| **QNX TCP Gateway** | `qnx/config/qnx_runtime.example.json` + env var `QNX_IPC_HMAC_KEY` | Validates `tcp_listen_host`, `tcp_listen_port` (`1..65535`), non-empty `hmac_key_env_var`; `qnx_gateway` refuses to start if env key `< 32` bytes. | **PASS** (HMAC secret never stored in JSON config). |
