# Problem & Solution

## Engineering Problem
Safety-critical simulation architectures often couple analytical scoring with final action approval in the same runtime process, making it difficult to guarantee deterministic constraints, timing bounds, and fail-closed isolation under crashes, delays, or configuration faults.

## SurgiSim-RT Solution
SurgiSim-RT separates **analytical intelligence** (Python FastAPI + 7 agents) from **independent deterministic safety supervision** (C11 QNX 8.0 subsystem):
- Requests cross an authenticated `SRT1` + `HMAC-SHA256` TCP bridge with monotonic replay sequence protection.
- The deterministic safety engine evaluates canonical SHA-256-verified policy bundles against 3D coordinates under monotonic deadline budgets.
- `DecisionArbitrator` enforces strict precedence (`QNX BLOCK > ANALYTICAL BLOCKED > FLAG > ADVISORY > APPROVED`) and fails closed on any supervision fault.
