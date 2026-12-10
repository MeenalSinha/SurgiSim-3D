# Safety Policy Architecture — SurgiSim-RT

**Project:** SurgiSim-RT  
**Date:** 2026-12-10  
**Goal:** Replace Phase 0's hardcoded Python rule methods (`_r001`–`_r007`) and fail-open JSON loading with a **centrally defined, versioned, declarative, deterministic safety-policy bundle** shared identically between the Host and QNX 8.0.

---

## 1. Policy Bundle Structure & Provenance

Policies are stored in a versioned configuration directory (path configured via `SAFETY_POLICY_BUNDLE_PATH`), validated at startup on both Host and QNX:
- `policy_version` (SemVer, e.g. `"1.0.0"`)
- `anatomy_definitions` (organ bounds, critical zones with center/radius/criticality/type)
- `rules[]`: ordered list of deterministic rules:
  - `rule_id` (e.g., `CR-001`)
  - `priority` (integer, lower = higher precedence)
  - `condition_type` (declarative enum: `ZONE_PENETRATION`, `ARTERIAL_PROXIMITY`, `NEURAL_PROXIMITY`, `RISK_THRESHOLD`, `BOUNDS_VIOLATION`)
  - `parameters` (e.g., `{"criticality": "critical"}` or `{"min_proximity_ratio": 0.4}`)
  - `outcome` (`BLOCK` | `FLAG` | `ALLOW`)
  - `reason_code` & `guideline_ref`

---

## 2. Rule Conflict Resolution & Determinism

1. **Strict Priority Order:** Rules are sorted by `(priority ASC, rule_id ASC)` at load time.
2. **Worst-Outcome Precedence:** `BLOCK > FLAG > ALLOW`. Any `BLOCK` rule short-circuits and returns `BLOCK`.
3. **Zero Implicit Fallbacks:** If the policy file is missing, unreadable, empty, or fails schema validation, **both** Host and QNX fail startup (or latch `FAULT` / `FAIL_CLOSED`). There is no `CR-DEFAULT -> APPROVED` fallthrough.

---

## 3. Host–QNX Policy Parity

- At startup, both Host and QNX compute the canonical **SHA-256 hash** of the active policy bundle (`policy_sha256`).
- Every `ActionProposal` includes `policy_version`; every `QnxSafetyDecision` and `HEALTH_RESP` returns `policy_version` + `policy_sha256`.
- If `host.policy_sha256 != qnx.policy_sha256`, the Host QNX Bridge **rejects** approvals (`FAIL_CLOSED`) until synchronized.
- Every audit entry records `policy_version` and `policy_sha256` for full historical traceability.
