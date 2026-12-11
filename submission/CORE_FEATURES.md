# Core Features

1. **Interactive 3D Workstation:** Synthetic organ models (`liver`, `brain`, `heart`) with 1:1 coordinate/radius parity between Three.js and backend/QNX geometry.
2. **Seven-Agent Analytical Pipeline:** Modular validation, synthetic anatomy lookup, mathematical distance-based risk scoring, fail-closed compliance, structured explainability, and append-only auditing.
3. **Deterministic QNX Safety Supervision:** Independent C11 policy engine with SHA-256 integrity, monotonic deadline enforcement, and watchdog fault latching.
4. **Security & Access Control:** JWT `HS256` auth, RBAC (`admin`, `researcher`, `auditor`), per-session ownership isolation, sliding-window rate limiting, and restart-persistent replay high-water marks.
5. **Observability & Durable Reporting:** End-to-end `correlation_id` tracing, `audit_events` + `system_events` append-only SQL triggers, trace reconstruction (`/v1/audit/reconstruct/{correlation_id}`), and DB-backed reports (`/v1/report`).
