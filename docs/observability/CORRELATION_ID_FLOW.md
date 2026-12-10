# Correlation ID Flow (Phase 14)

1. Client optionally sends `X-Correlation-ID` header (or FastAPI generates a UUIDv4 `corr-<uuid>`).
2. `POST /v1/simulate` propagates `correlation_id` into:
   - Seven-Agent execution context (`AuditAgent`, pipeline metadata)
   - `QnxBridgeClient` TCP `SRT1` frame payload (`correlation_id`)
   - `SimulationActionModel.correlation_id` (indexed column)
   - `AuditEventModel.correlation_id` (append-only audit table)
   - `SystemEventModel.correlation_id`
   - HTTP response JSON (`correlation_id`) and `X-Correlation-ID` response header
3. `GET /v1/audit/reconstruct/{correlation_id}` queries all three tables by `correlation_id` and returns a unified timeline (`actions`, `audit_events`, `system_events`), enforcing session ownership for non-admin/non-auditor callers.
