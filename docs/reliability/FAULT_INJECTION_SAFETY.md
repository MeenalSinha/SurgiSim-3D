# Fault Injection Safety Guardrails

1. Every fault injection test runs strictly inside ephemeral `tmp_path` directories and dynamic loopback ports (`127.0.0.1:0` / ephemeral).
2. No fault test modifies production configuration, production databases, or `qnx/config/safety_policy.example.json`.
3. No fault injection hook disables `DecisionArbitrator`, HMAC-SHA256 verification, replay protection, or SQLite/PostgreSQL append-only triggers in production code.
4. Host `QNX_TEST_DOUBLE` servers are explicitly tagged and isolated inside test modules.
