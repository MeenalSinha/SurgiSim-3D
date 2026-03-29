# SurgiSim-3D

## Quick Start

```bash
# 1. Clone and enter project
cd surgisim-3d

# 2. Start backend (Terminal 1)
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# 3. Start frontend (Terminal 2)
cd frontend
npm install && npm run dev

# 4. Open in browser
# http://localhost:5173
```

Or use the one-command launcher:
```bash
chmod +x start.sh && ./start.sh   # Mac/Linux
start.bat                           # Windows
```


Pre-Operative Surgical Decision AI System with Compliance Guardrails

Each surgical action triggers a coordinated multi-agent loop involving risk analysis, compliance validation, explanation generation, and audit logging. For instance, if an incision intersects a critical artery, the compliance agent flags the action as unsafe and prevents progression. All agent decisions are logged with timestamps and reasoning, ensuring full traceability.

A multi-agent AI system that executes a full pre-operative surgical workflow, acting as an intelligent flight simulator for surgeons — patient-specific and AI-governed.

---

## Architecture Overview

```
Patient Data (Input)
        |
        v
  [1] Input Agent          - Normalizes patient scan data, computes baseline risk profile
        |
        v
  [2] Anatomy Agent        - Generates 3D anatomical model with critical zone coordinates
        |
        v
  [3] Simulation Agent     - Captures user surgical actions from 3D interface
        |
        v
  [4] Risk Analysis Agent  - Predicts bleeding/nerve/complication risk (core AI)
        |
        v
  [5] Compliance Agent     - Enforces safety guardrails (BLOCKED / FLAGGED / APPROVED)
        |
        v
  [6] Explainability Agent - Generates human-readable reasoning and safer alternatives
        |
        v
  [7] Audit Agent          - Logs every decision step for full traceability
```

---

## Project Structure

```
surgisim-3d/
├── backend/
│   ├── main.py                          # FastAPI application entry point
│   ├── requirements.txt
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── input_agent.py               # Agent 1: Patient data processing
│   │   ├── anatomy_agent.py             # Agent 2: 3D model generation
│   │   ├── risk_agent.py                # Agent 4: Risk analysis (core AI)
│   │   ├── compliance_agent.py          # Agent 5: Safety guardrails
│   │   ├── explainability_agent.py      # Agent 6: AI reasoning
│   │   ├── audit_agent.py               # Agent 7: Decision logging
│   │   └── orchestrator.py             # Multi-agent pipeline coordinator
│   ├── core/
│   │   ├── __init__.py
│   │   └── state.py                    # Simulation state manager
│   └── api/
│       └── __init__.py
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── postcss.config.js
│   └── src/
│       ├── main.jsx
│       ├── App.jsx                      # Root app, layout orchestration
│       ├── utils/
│       │   └── api.js                   # Axios API service layer
│       ├── styles/
│       │   └── index.css               # Global styles, CSS variables
│       └── components/
│           ├── Header.jsx               # Top navigation bar
│           ├── Sidebar.jsx              # Patient profile, agent status
│           ├── AgentPipeline.jsx        # Pipeline step visualization
│           ├── OrganViewer.jsx          # 3D organ renderer (Three.js/R3F)
│           ├── RiskPanel.jsx            # Risk score and structure display
│           ├── CompliancePanel.jsx      # Compliance status and rules
│           ├── ExplanationPanel.jsx     # AI reasoning and alternatives
│           ├── AuditLog.jsx             # Decision history log
│           ├── ReportModal.jsx          # Post-simulation summary report
│           └── StatusBar.jsx            # Bottom status indicator
├── docs/
│   └── example_input.json              # Sample patient data payload
└── README.md
```

---

## Setup Instructions

### Prerequisites

- Python 3.11+
- Node.js 18+
- npm or yarn

---

### Backend Setup

```bash
cd surgisim-3d/backend

# Create virtual environment
python -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start the server
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at: http://localhost:8000

Interactive API docs: http://localhost:8000/docs

---

### Frontend Setup

```bash
cd surgisim-3d/frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

The frontend will be available at: http://localhost:5173

---

## Usage Guide

1. Open http://localhost:5173 in your browser
2. The demo patient (DEMO-001, Liver, Age 54) loads automatically
3. The 3D organ model renders in the center viewport
4. Click anywhere on the organ surface to simulate a surgical incision
5. Watch the Agent Pipeline bar animate through all 7 agents
6. Review results in the right panel tabs:
   - Risk: Risk score gauge, component breakdown, affected structures
   - Compliance: Guardrail status, triggered safety rules
   - Reasoning: AI explanation, safer alternatives, reasoning chain
   - Audit: Full decision history log
7. Click "View Report" to see the post-simulation summary

---

## API Reference

### GET /patient/demo
Load the demo patient and initialize anatomy model.

### POST /patient/load
Load a custom patient profile.
```json
{
  "patient_id": "PT-001",
  "age": 62,
  "organ": "liver",
  "comorbidities": ["hypertension", "diabetes"],
  "scan_metadata": { "resolution": "1.0mm", "modality": "CT" }
}
```

### POST /simulate
Run the full agent pipeline for a surgical action.
```json
{ "x": 0.1, "y": 0.2, "z": 0.0, "action_type": "incision" }
```

Response:
```json
{
  "risk_score": 0.87,
  "risk_level": "critical",
  "compliance_status": "BLOCKED",
  "can_proceed": false,
  "affected_structures": [...],
  "component_risks": {
    "bleeding_risk": 0.91,
    "nerve_damage_risk": 0.12,
    "complication_probability": 0.74
  },
  "explanation": {...},
  "triggered_rules": [...],
  "audit_entry": {...}
}
```

### GET /audit-log
Returns full session decision history.

### GET /report
Returns post-simulation summary report.

### POST /reset
Resets simulation session state.

---

## Compliance Rules

| Rule ID | Name | Trigger | Status |
|---------|------|---------|--------|
| CR-001 | Critical Structure Penetration | Inside critical zone | BLOCKED |
| CR-002 | Catastrophic Risk Threshold | Risk >= 0.85 | BLOCKED |
| CR-003 | High Risk Arterial Proximity | Artery proximity < 40% | FLAGGED |
| CR-004 | High Overall Risk | Risk 0.55-0.85 | FLAGGED |
| CR-005 | Nerve Region Proximity | Nerve proximity < 60% | FLAGGED |
| CR-006 | Moderate Risk | Risk 0.25-0.55 | ADVISORY |
| CR-007 | Safe Action | Risk < 0.25 | APPROVED |

---

## Supported Organs

| Organ | Critical Zones | Notes |
|-------|---------------|-------|
| Liver | Portal Vein, Hepatic Artery, Bile Duct, IVC, Hepatic Veins | Default demo organ |
| Brain | Motor Cortex, Broca's Area, Middle Cerebral Artery, Optic Tract | Highest risk multiplier |
| Kidney | Renal Artery, Ureter, Collecting System | Retroperitoneal approach |

---

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, Vite, Tailwind CSS |
| 3D Rendering | Three.js, @react-three/fiber, @react-three/drei |
| Backend | Python, FastAPI, Uvicorn |
| Agent Orchestration | Custom multi-agent pipeline (orchestrator.py) |
| HTTP Client | Axios |
| Data | Mock DICOM-like JSON (no real patient data) |

---

## Key Design Decisions

- All agents are stateless pure functions — side effects only via SimulationState
- Risk model uses distance-weighted criticality scoring, not hardcoded thresholds
- Compliance rules are evaluated in priority order; first BLOCKED match stops chain
- Audit entries are immutable append-only records
- Frontend polling is avoided; full result returned in single /simulate response
- No real medical data is used or required

---

## Disclaimer

SurgiSim-3D is a research prototype for demonstrating multi-agent AI architecture and compliance guardrail systems. It uses synthetic anatomical data and rule-based mock AI logic. It is not intended for clinical use, medical training, or actual surgical decision support.
