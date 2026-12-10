# Deterministic Safety Engine (Phase 5) — SurgiSim-RT

**Date:** 2026-12-10  
**Components:** `qnx/src/crypto/sha256.c`, `qnx/src/config/policy_config.c`, `qnx/src/supervisor/safety_engine.c`

---

## 1. Policy Schema & Strict Validation
- **Metadata:** `schema_version` (`1`), `policy_id`, `policy_version` (`1.x`), `unmatched_outcome` (`BLOCK` or `FLAG` — **never `ALLOW`**).
- **Anatomy Definitions (`organs[]`):** `organ_id`, `coordinate_frame`, `units`, `min/max` bounds, and `zones[]` (`zone_id`, `zone_type`, `criticality`, `center_x/y/z`, `radius > 0`).
- **Rules (`rules[]`):** `rule_id`, `priority` (`> 0`), `condition_type` (`BOUNDS_VIOLATION`, `ZONE_PENETRATION`, `ARTERIAL_PROXIMITY`, `NEURAL_PROXIMITY`, `RISK_THRESHOLD`), `threshold`, `outcome` (`ALLOW`, `FLAG`, `BLOCK`), `reason_code`, `guideline_ref`.
- Rejects missing/empty files, `NaN`/`Inf`, negative radii, invalid bounds (`min >= max`), duplicate organ/zone/rule IDs, unsupported conditions/outcomes, and `unmatched_outcome == "ALLOW"`.

## 2. Canonical SHA-256 Policy Fingerprint
- Uses standard **FIPS 180-4 SHA-256** (`surgisim_sha256.c`), verified against NIST test vectors.
- Computes SHA-256 over canonical serialized fields (`SCHEMA`, `ID`, `VER`, `UNMATCHED`, `ORGAN`, `ZONE`, sorted `RULE`), independent of JSON whitespace, file mtime, or OS paths.
- **Security Note:** SHA-256 provides content identification/change detection, not cryptographic message authentication (which belongs to Phase 9/12).

## 3. Deterministic Evaluation & Conflict Resolution
- Rules are sorted at load time by `(priority ASC, rule_id ASC)`.
- Worst-outcome precedence: `BLOCK > FLAG > ALLOW`.
- Policy version/SHA-256 mismatch, non-finite coordinates, unsupported organ/frame, or latched fault all force `BLOCK`.
- No dynamic heap allocation occurs inside `surgisim_safety_engine_evaluate()`.
