# Phase 9 Implementation Report — FastAPI–QNX Communication Bridge

**Project:** SurgiSim-RT  
**Date:** 2026-12-10  
**Status:** **COMPLETE WITH WARNINGS** (Host-side TCP framing, HMAC-SHA256, replay protection, arbitration, and FastAPI integration **PASS**; live QNX QEMU gateway connectivity **BLOCKED** pending QNX SDP 8.0 & QEMU)

---

## 1. Architecture & Implemented Components
- **Bridge Package (`backend/qnx_bridge/`):**
  - [protocol.py](../../backend/qnx_bridge/protocol.py): `SRT1` magic (`0x53525431`), protocol version `1`, `MsgType` (`ACTION_PROPOSAL=1`, `SAFETY_DECISION=2`, `HEALTH_REQ=3`, `HEALTH_RESP=4`), 12-byte network-order header `!4sHHI`, 32-byte HMAC-SHA256 tag.
  - [integrity.py](../../backend/qnx_bridge/integrity.py): `compute_hmac()` & constant-time `verify_hmac()` (`hmac.compare_digest`), rejecting missing/weak keys (`< 32` bytes).
  - [framing.py](../../backend/qnx_bridge/framing.py): `encode_frame()`, `decode_header()`, `decode_payload_and_verify()`, async `read_frame()` handling partial TCP reads, unexpected EOF, oversized payloads before allocation, invalid UTF-8, and malformed JSON.
  - [models.py](../../backend/qnx_bridge/models.py): Strict Pydantic v2 `ActionProposal`, `Position3D`, `QnxSafetyDecision`, and `QnxHealthResponse`.
  - [health.py](../../backend/qnx_bridge/health.py): Bounded `ReplayProtectionCache` (rejecting duplicate `request_id`, non-monotonic `sequence_num`, and stale responses) + `BridgeHealthStatus`.
  - [client.py](../../backend/qnx_bridge/client.py): Async `QnxBridgeClient` (`asyncio.open_connection`, serialized `asyncio.Lock`, timeouts, policy version/SHA-256 verification, fail-closed error handling).
- **Decision Arbitration (`backend/core/arbitrator.py`):**
  - `DecisionArbitrator` & `FinalArbitrationResult` (`can_proceed=False`, `final_decision="FAIL_CLOSED"` default). Enforces `QNX BLOCK > Analytical BLOCKED > FLAG/FLAGGED > ADVISORY > APPROVED` and fails closed on QNX unavailability, timeout, HMAC failure, stale response, policy mismatch, deadline miss, or unhealthy supervisor.
- **FastAPI Integration (`backend/main.py`, `backend/agents/orchestrator.py`):**
  - `lifespan` initializes and cleanly closes `QnxBridgeClient`; `/v1/simulate` enforces `require_qnx=settings.qnx_bridge_enabled` via `DecisionArbitrator`.

- **Native QNX C11 TCP-to-IPC Gateway (`qnx/`):**
  - [hmac_sha256.c](../../qnx/src/crypto/hmac_sha256.c) & [hmac_sha256.h](../../qnx/include/surgisim/crypto/hmac_sha256.h): Standard RFC 2104 HMAC-SHA256 over FIPS 180-4 SHA-256 with constant-time verification and zeroized key buffers.
  - [tcp_bridge.c](../../qnx/src/gateway/tcp_bridge.c) & [tcp_bridge.h](../../qnx/include/surgisim/gateway/tcp_bridge.h): Portable `SRT1` frame parser/encoder translating TCP JSON (`ACTION_PROPOSAL`, `HEALTH_REQ`) to/from native QNX IPC (`SURGISIM_MSG_ACTION_PROPOSAL`, `SURGISIM_MSG_SAFETY_DECISION`, `SURGISIM_MSG_HEALTH_REQUEST`, `SURGISIM_MSG_HEALTH_RESPONSE`).
  - [qnx_gateway/main.c](../../qnx/apps/qnx_gateway/main.c): Implements `#ifdef __QNX__` POSIX TCP listener + native IPC forwarding (configured via `tcp_listen_host`, `tcp_listen_port`, and `hmac_key_env_var`, refusing to start if HMAC key `< 32` bytes), while preserving `--ping` diagnostic mode.

---

## 2. Verification Evidence
- `qnx/tests/unit/test_gateway_bridge.c`: C11 cross-language `SRT1` + `HMAC-SHA256` golden vector and TCP-to-IPC translation **PASSED** in CMake Debug & Release (`/W4 /WX`).
- `backend/tests/test_phase9_bridge_and_arbitration.py`: Framing, cross-language byte vector, HMAC tamper, weak key rejection, partial TCP reads/EOF, replay/stale detection, policy mismatch, timeout, unavailable server, concurrent requests, non-boolean `can_proceed` rejection, and full arbitration matrix all **PASSED**.
- `backend/tests/test_cross_phase_integration.py`: Live `httpx.AsyncClient` ASGI flow against deterministic local TCP test server verified `ALLOW`, `BLOCK`, `tampered HMAC`, `policy mismatch`, `deadline_miss`, and `server stopped -> FAIL_CLOSED`.
- **Live QNX QEMU Verification:** **BLOCKED** (QNX SDP 8.0 & QEMU not installed on host).
