# System Architecture

See editable Mermaid sources in [submission/diagrams/](diagrams):
- [system_architecture.mmd](diagrams/system_architecture.mmd) — Full stack from React Three.js UI to QNX C11 supervisor and PostgreSQL/SQLite persistence.
- [qnx_decision_flow.mmd](diagrams/qnx_decision_flow.mmd) — Sequence diagram of `/v1/simulate` -> `SRT1` + `HMAC-SHA256` -> `DecisionArbitrator` -> atomic commit.
- [failure_handling.mmd](diagrams/failure_handling.mmd) — Fail-closed decision tree.
- [agent_pipeline.mmd](diagrams/agent_pipeline.mmd) — Seven-agent analytical pipeline.
- [deployment_architecture.mmd](diagrams/deployment_architecture.mmd) — Containerized app stack + external licensed QNX 8.0 target.
