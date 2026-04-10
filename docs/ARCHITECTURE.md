# System Architecture

SurgiSim-3D is built on a **Modular Multi-Agent Architecture** designed for high reliability, explainability, and safety in medical decision-support contexts.

## 🏛️ High-Level Design

The system follows a decoupled Client-Server model with a specialized Agent Orchestration layer.

```mermaid
graph TD
    Client[React Frontend] <--> API[FastAPI Gateway]
    API <--> ORC[Agent Orchestrator]
    
    subgraph "7-Agent Pipeline"
        ORC --> I[Input Agent]
        ORC --> A[Anatomy Agent]
        ORC --> S[Simulation Agent]
        ORC --> R[Risk Agent]
        ORC --> C[Compliance Agent]
        ORC --> E[Explainability Agent]
        ORC --> AU[Audit Agent]
    end
    
    ORC <--> DB[(SurgiSim DB)]
    ORC <--> Store[Session Store]
```

---

## 🤖 The Agent Council

### 1. Input Agent
- **Responsibility**: Data integrity and normalization.
- **Input**: Raw patient metadata (JSON).
- **Process**: Validates age, organ type, and calculates a baseline risk score based on comorbidities.

### 2. Anatomy Agent
- **Responsibility**: Functional anatomical modeling.
- **Process**: Generates a 3D coordinate map of the target organ, including "Critical Zones" (e.g., Hepatic Artery for Liver, Motor Cortex for Brain).

### 3. Simulation Agent
- **Responsibility**: UI-to-Engine bridging.
- **Process**: Captures the exact (x, y, z) coordinates and action type (incision, cauterize) from the Three.js viewport.

### 4. Risk Analysis Agent
- **Responsibility**: Mathematical risk modeling.
- **Logic**: Performs Euclidean distance checks against all critical zones. 
- **Output**: Multi-factor risk score (0.0 to 1.0) and a list of affected structures.

### 5. Compliance Agent
- **Responsibility**: Safety guardrail enforcement.
- **Logic**: Rule-based engine with priority ordering.
- **Statuses**:
    - **BLOCKED**: If risk > 0.85 or critical structure hit.
    - **FLAGGED**: If risk > 0.55 or artery boundary proximity.
    - **APPROVED**: Safe procedure.

### 6. Explainability Agent (XAI)
- **Responsibility**: Human-AI alignment.
- **Output**: Generates natural language reasoning explaining the risk analysis and suggests safer alternative coordinates.

### 7. Audit Agent
- **Responsibility**: Immutable logging.
- **Output**: Creates a cryptographically-friendly JSON entry for every decision, persisted to the database.

---

## 💾 Data Persistence & State

### Session Management
- **Store**: Multi-session capable via `SessionStore`.
- **Isolation**: Each `patient_id` or `session_id` has its own isolated `SimulationState`.
- **Thread Safety**: State transitions are serialized via the Orchestrator.

### Database Schema
We use **aiosqlite** for non-blocking I/O.
- **Audit Table**: Stores every simulation step.
- **Sessions**: Tracks active patient profiles and current progress.

---

## 🛡️ Production Readiness Features

1.  **JWT Authentication**: Secure API access via bearer tokens.
2.  **Rate Limiting**: Protects simulation endpoints from abuse (60 req/min).
3.  **Request Tracing**: `X-Request-ID` headers link frontend logs with backend agent trails.
4.  **Input Guardrails**: Pydantic v2 ensures only finite, bounded coordinates are processed.
5.  **Lifespan Management**: Graceful shutdown and database connection pooling.

---

## 📈 Scalability Path

- **Horizontal**: All agents are stateless, allowing the orchestrator to scale across multiple workers (Uvicorn).
- **Session Externalization**: Ready to move from in-memory session stores to Redis for cluster-wide consistency.
- **AI Upgrades**: The Risk Agent interface is designed to swap distance-rule logic for ML-inference models (PyTorch/TensorFlow) without breaking the pipeline.
