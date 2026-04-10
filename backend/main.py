"""
SurgiSim-3D — FastAPI Application Entry Point

Production features implemented:
  - Pydantic v2 input validation with bounds + NaN guard
  - CORS via CORS_ORIGINS environment variable
  - Request ID middleware (X-Request-ID tracing)
  - Rate limiting: 60 req/min per IP on /simulate (configurable)
  - Structured JSON logging on every request
  - API versioning under /v1/
  - Paginated audit log
  - Session-aware state (multi-session capable via session store)
  - /health and /v1/health endpoints for monitoring
"""
import math
import os
import time
import json
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from agents.orchestrator import AgentOrchestrator
from api.auth import router as auth_router, get_current_user
from core.database import init_db
from core.logging import get_logger
from core.session_store import get_session_store
from core.state import SimulationState
from middleware.rate_limit import RateLimitMiddleware
from middleware.request_id import RequestIDMiddleware, get_request_id

log = get_logger("surgisim.api")

# ── Helpers ───────────────────────────────────────────────────────────────────

DEMO_DATA_PATH = "data/demo_patient.json"
if os.path.exists(DEMO_DATA_PATH):
    with open(DEMO_DATA_PATH) as f:
        DEMO_DATA = json.load(f)
else:
    DEMO_DATA = {}

async def _load_demo(orc: AgentOrchestrator, state: SimulationState) -> dict:
    """Load demo patient into state, return anatomy model."""
    profile = await orc.run_input_agent(DEMO_DATA)
    anatomy = await orc.run_anatomy_agent(profile)
    return anatomy

async def _get_session(session_id: str) -> tuple[AgentOrchestrator, SimulationState]:
    store = get_session_store()
    state = await store.get_or_create(session_id)
    orc = AgentOrchestrator(state)
    return orc, state

# ── Lifespan ──────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("SurgiSim-3D starting", extra={"version": "1.0.0"})
    from core.seeding import seed_production_data
    await init_db()
    await seed_production_data()
    
    # Pre-warm the demo session
    store = get_session_store()
    state = await store.get_or_create("DEMO")
    orc = AgentOrchestrator(state)
    await _load_demo(orc, state)
    await store.save("DEMO", state)
    log.info("Demo session pre-warmed")
    
    yield
    log.info("SurgiSim-3D shutting down")

# ── App ───────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="SurgiSim-3D API",
    description="Multi-agent pre-operative surgical decision system",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        o.strip()
        for o in os.environ.get(
            "CORS_ORIGINS", "http://localhost:5173,http://localhost:3000,http://localhost"
        ).split(",")
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(RequestIDMiddleware)

app.include_router(auth_router, prefix="/v1")

@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.monotonic()
    response = await call_next(request)
    duration_ms = round((time.monotonic() - start) * 1000, 2)
    log.info(
        "request",
        extra={
            "method":      request.method,
            "path":        request.url.path,
            "status":      response.status_code,
            "duration_ms": duration_ms,
            "request_id":  get_request_id(),
        },
    )
    return response

# ── Schemas ───────────────────────────────────────────────────────────────────

class SimulateRequest(BaseModel):
    x:           float = Field(..., ge=-10.0, le=10.0)
    y:           float = Field(..., ge=-10.0, le=10.0)
    z:           float = Field(..., ge=-10.0, le=10.0)
    action_type: Optional[str] = Field("incision", pattern=r"^(incision|probe|biopsy|cauterize)$")
    patient_id:  Optional[str] = Field("DEMO", max_length=64)

    @field_validator("x", "y", "z")
    @classmethod
    def reject_non_finite(cls, v: float) -> float:
        if not math.isfinite(v):
            raise ValueError("Coordinate must be finite")
        return round(v, 6)

class PatientDataRequest(BaseModel):
    patient_id:    str = Field(..., min_length=1, max_length=64)
    age:           int = Field(..., ge=0, le=120)
    organ:         str = Field(..., pattern=r"^(liver|brain|kidney)$")
    comorbidities: list[str] = Field(default_factory=list)
    scan_metadata: dict = Field(default_factory=dict)

# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/", include_in_schema=False)
def root():
    return {"status": "SurgiSim-3D API running", "version": "1.0.0"}

@app.get("/v1/health", tags=["monitoring"])
async def health():
    return {"status": "healthy", "request_id": get_request_id()}

@app.get("/v1/patient/demo", tags=["patient"])
async def get_demo_patient():
    store = get_session_store()
    state = await store.get_or_create("DEMO")
    orc = AgentOrchestrator(state)
    anatomy = await _load_demo(orc, state)
    await store.save("DEMO", state)
    return {**DEMO_DATA, "anatomy_model": anatomy, "session_id": "DEMO"}

@app.post("/v1/patient/load", tags=["patient"])
async def load_patient(data: PatientDataRequest):
    store = get_session_store()
    state = await store.get_or_create(data.patient_id)
    orc = AgentOrchestrator(state)
    profile = await orc.run_input_agent(data.model_dump())
    anatomy = await orc.run_anatomy_agent(profile)
    await store.save(data.patient_id, state)
    return {"patient_id": data.patient_id, "anatomy_model": anatomy, "status": "loaded"}

@app.post("/v1/simulate", tags=["simulation"])
async def simulate_action(req: SimulateRequest, current_user: str = Depends(get_current_user)):
    session_id = req.patient_id or "DEMO"
    orc, state = await _get_session(session_id)
    
    if not state.anatomy_model:
        if session_id == "DEMO":
            await _load_demo(orc, state)
        else:
            raise HTTPException(status_code=400, detail="Load patient first")

    try:
        result = await orc.run_full_pipeline(
            action={"x": req.x, "y": req.y, "z": req.z, "type": req.action_type},
            patient_id=session_id
        )
        await get_session_store().save(session_id, state)
        return result
    except Exception as e:
        log.error("pipeline_error", extra={"error": str(e)})
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/v1/audit-log", tags=["audit"])
async def get_audit_log(patient_id: str = "DEMO", page: int = 1, per_page: int = 50):
    _, state = await _get_session(patient_id)
    structured = [e for e in state.audit_log if "compliance_decision" in e]
    start = (page - 1) * per_page
    return {
        "total": len(structured),
        "entries": list(reversed(structured))[start:start+per_page]
    }

@app.get("/v1/report", tags=["report"])
async def get_report(patient_id: str = "DEMO", current_user: str = Depends(get_current_user)):
    orc, _ = await _get_session(patient_id)
    return orc.generate_report()

@app.post("/v1/reset", tags=["session"])
async def reset_simulation(patient_id: str = "DEMO"):
    store = get_session_store()
    state = SimulationState()
    orc = AgentOrchestrator(state)
    await _load_demo(orc, state)
    await store.save(patient_id, state)
    return {"status": "reset"}

@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    log.error("unhandled_exception", extra={"error": str(exc)})
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
