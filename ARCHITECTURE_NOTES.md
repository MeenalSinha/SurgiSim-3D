# SurgiSim-3D — Architecture Notes

## Current Architecture (Single-Session Prototype)

```
Client Browser
      |
      | HTTP (Axios, CORS)
      v
FastAPI (main.py)
  - Input validation (Pydantic, bounds, NaN guard)
  - CORS via CORS_ORIGINS env var
  - /health endpoint for monitoring
      |
      v
AgentOrchestrator (agents/orchestrator.py)
  - Sequential 7-agent pipeline
  - Shared SimulationState (in-process memory)
      |
      +---> InputAgent          (patient data normalization)
      +---> AnatomyAgent        (3D model + zone generation)
      +---> SimulationAgent     (action capture, state)
      +---> RiskAnalysisAgent   (Euclidean distance AI model)
      +---> ComplianceAgent     (7-rule priority-ordered guardrails)
      +---> ExplainabilityAgent (reasoning + alternatives)
      +---> AuditAgent          (immutable structured log)
      |
      v
SimulationState (core/state.py)
  - In-memory: action_counter, audit_log, patient_data, anatomy_model
  - Thread-safe for single-worker uvicorn
  - NOT safe for multi-worker (see below)
```

---

## Production Migration Path

### Problem 1: In-Memory State
`SimulationState` lives in-process. With multiple uvicorn workers
(`WORKERS=4`), each worker has its own state — sessions are inconsistent.

**Fix:** Replace SimulationState with Redis or PostgreSQL:

```python
# Example: Redis-backed session
import redis
import json

r = redis.Redis(host='localhost', port=6379)

def get_state(session_id: str) -> dict:
    raw = r.get(f"session:{session_id}")
    return json.loads(raw) if raw else {}

def set_state(session_id: str, state: dict):
    r.setex(f"session:{session_id}", 3600, json.dumps(state))
```

Pass `session_id` as a request header (`X-Session-ID`).

### Problem 2: No Authentication
All endpoints are public. Add JWT authentication:

```
pip install python-jose[cryptography] passlib[bcrypt]
```

Add `Depends(get_current_user)` to sensitive routes.

### Problem 3: Rate Limiting
The `/simulate` endpoint has no rate limit. Add:

```
pip install slowapi
```

```python
from slowapi import Limiter
from slowapi.util import get_remote_address
limiter = Limiter(key_func=get_remote_address)

@app.post("/simulate")
@limiter.limit("30/minute")
def simulate_action(req: SimulateRequest, request: Request):
    ...
```

### Problem 4: Lambda in ComplianceRules
Lambda functions in `COMPLIANCE_RULES` class body prevent pickling,
which breaks multiprocessing workers. For production, convert lambdas
to named methods:

```python
def _cr001_condition(self, risk, structures):
    return any(s["inside_zone"] and s["criticality"] == "critical" for s in structures)
```

### Problem 5: Audit Log Persistence
Currently audit entries are lost on server restart. Add PostgreSQL:

```sql
CREATE TABLE audit_entries (
    entry_id    VARCHAR(64) PRIMARY KEY,
    session_id  VARCHAR(16) NOT NULL,
    timestamp   TIMESTAMPTZ NOT NULL,
    action_json JSONB NOT NULL,
    risk_json   JSONB NOT NULL,
    compliance_json JSONB NOT NULL,
    outcome_json JSONB NOT NULL
);
CREATE INDEX ON audit_entries(session_id);
CREATE INDEX ON audit_entries(timestamp);
```

---

## Scaling Architecture (Target)

```
                    Load Balancer (nginx)
                           |
             +-------------+-------------+
             |             |             |
        Worker 1      Worker 2      Worker 3   (uvicorn)
             |             |             |
             +------+------+------+------+
                    |             |
                  Redis       PostgreSQL
               (sessions)    (audit log)
```

---

## AI Model Upgrade Path

Current: Rule-based distance scoring (no ML inference).

To upgrade `RiskAnalysisAgent` to a real ML model:

1. Collect training data from simulation logs
2. Train a regressor (XGBoost / MLP) on (x, y, z, zone_distances) -> risk_score
3. Export model: `joblib.dump(model, 'risk_model.pkl')`
4. Load in agent: `self.model = joblib.load('risk_model.pkl')`
5. Replace `_classify_risk()` with `model.predict([[x, y, z, ...]])`

The agent interface (`.analyze()`) does not change — only the internals.
This is the key architectural benefit of the agent pattern.
