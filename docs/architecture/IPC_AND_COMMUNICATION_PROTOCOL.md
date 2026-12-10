# IPC and Communication Protocol — SurgiSim-RT

**Project:** SurgiSim-RT  
**Protocol Version:** `1.0` (`SURGISIM_PROTO_V1 = 1`)  
**Date:** 2026-12-10

---

## 1. Coordinate System & Units (Derived from Phase 0 Audit)

From `backend/main.py:126-139` and `backend/data/anatomy_library.json`:
- **Coordinate Frame:** Organ-centered 3D Cartesian space (`x`, `y`, `z` in normalized organ units, `float64` / `double`).
- **Bounds:** `x, y, z ∈ [-10.0, 10.0]`, finite (`!isnan && !isinf`).
- **Allowed `action_type` values:** `incision` (`1`), `probe` (`2`), `biopsy` (`3`), `cauterize` (`4`).

---

## 2. Host-to-QNX Transport & Framing

- **Transport:** Persistent TCP connection (with optional TLS/mTLS in production) between FastAPI `QnxBridgeClient` and QNX `qnx_gateway`.
- **Message Framing:** Length-prefixed binary header + UTF-8 JSON (or fixed C struct for native IPC) + integrity tag:
  - `magic`: `4 bytes` (`0x53525431`, `"SRT1"`)
  - `protocol_version`: `uint16` (`1`)
  - `msg_type`: `uint16` (`1 = ACTION_PROPOSAL`, `2 = SAFETY_DECISION`, `3 = HEALTH_REQ`, `4 = HEALTH_RESP`)
  - `payload_len`: `uint32` (strictly bounded, e.g., `<= MAX_MESSAGE_BYTES` configurable, default `16384`)
  - `payload`: `payload_len bytes` (UTF-8 JSON over TCP; converted by `qnx_gateway` into fixed-size C struct `qnx_ipc_msg_t` for native `MsgSend`/`MsgReceive`)
  - `hmac_sha256` (or `crc32c` + TLS): `32 bytes` HMAC-SHA256 over header + payload using shared key from environment/secret store (protects against tampering and replay).

---

## 3. Versioned Message Schemas

### 3.1 `ActionProposal` (Host -> QNX Gateway -> QNX Supervisor)
```json
{
  "protocol_version": 1,
  "request_id": "REQ-8F3A12B4",
  "sequence_num": 42,
  "session_id": "SESS-001",
  "action_id": "ACT-0042",
  "organ": "liver",
  "action_type": "incision",
  "position": { "x": 0.1, "y": 0.2, "z": 0.0 },
  "coordinate_frame": "organ_local_cartesian",
  "anatomy_version": "1.0.0",
  "policy_version": "1.0.0",
  "patient_baseline_risk": 0.25,
  "request_timestamp_utc": "2026-12-10T08:45:00.000Z"
}
```

### 3.2 `AnalyticalAssessment` (Host Internal — 7-Agent Output)
Produced by `RiskAnalysisAgent` + `ComplianceGuardrailAgent` + `ExplainabilityAgent`:
```json
{
  "model_version": "1.2.0",
  "analytical_decision": "BLOCKED",
  "risk_score": 0.91,
  "risk_level": "critical",
  "affected_structures": [ { "id": "portal_vein", "distance": 0.0, "inside_zone": true } ],
  "explanation": { "primary_explanation": "...", "action_summary": "..." }
}
```

### 3.3 `QnxSafetyDecision` (QNX Supervisor -> QNX Gateway -> Host)
```json
{
  "protocol_version": 1,
  "request_id": "REQ-8F3A12B4",
  "sequence_num": 42,
  "decision_status": "BLOCK",
  "applicable_rule_ids": ["QNX-CR-001", "QNX-CR-002"],
  "reason_codes": ["CRITICAL_ZONE_PENETRATION"],
  "processing_duration_ns": 142000,
  "deadline_ns": 5000000,
  "deadline_met": true,
  "supervisor_health": "HEALTHY",
  "policy_version": "1.0.0",
  "policy_sha256": "<hex>"
}
```

### 3.4 `FinalArbitrationResult` (Host Backend -> Frontend & Audit DB)
```json
{
  "correlation_id": "REQ-8F3A12B4",
  "session_id": "SESS-001",
  "action_id": "ACT-0042",
  "analytical_outcome": "APPROVED",
  "qnx_outcome": "BLOCK",
  "final_decision": "BLOCKED",
  "can_proceed": false,
  "fail_closed_triggered": false,
  "arbitration_reason": "QNX Safety Supervisor issued BLOCK (QNX-CR-001); analytical approval overridden.",
  "qnx_telemetry": { "processing_duration_ns": 142000, "deadline_met": true, "policy_version": "1.0.0" }
}
```

---

## 4. Reliability & Security Controls

- **Duplicate & Replay Handling:** `qnx_gateway` tracks `(session_id, sequence_num)` and `request_id` in a bounded ring cache; strictly increasing `sequence_num` or duplicate `request_id` rejection prevents replay.
- **Timeout & Recovery:** `QnxBridgeClient` enforces a configurable `QNX_REQUEST_TIMEOUT_MS`. On timeout or socket error, it immediately returns `UNAVAILABLE` (triggering `FAIL_CLOSED`), closes the socket, and enters a background health-check backoff loop (`/v1/health` reports `qnx_status: "DEGRADED"` until `HEALTH_RESP` succeeds with matching `policy_version`).
- **Schema Evolution:** Unknown `protocol_version` is rejected immediately by both `qnx_gateway` and `QnxBridgeClient` (fail closed).
