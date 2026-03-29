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
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from agents.orchestrator import AgentOrchestrator
from core.logging import get_logger
from core.session_store import get_session_store
from core.state import SimulationState
from middleware.rate_limit import RateLimitMiddleware
from middleware.request_id import RequestIDMiddleware, get_request_id

log = get_logger("surgisim.api")

# ── Lifespan ──────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("SurgiSim-3D starting", extra={"version": "1.0.0"})
    # Pre-warm the demo session so first request is fast
    store = get_session_store()
    state = store.get_or_create("DEMO")
    orc = AgentOrchestrator(state)
    _load_demo(orc, state)
    store.save("DEMO", state)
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

# Middleware (order matters: outermost = first executed)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        o.strip()
        for o in os.environ.get(
            "CORS_ORIGINS", "http://localhost:5173,http://localhost:3000"
        ).split(",")
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(RequestIDMiddleware)


# ── Request logging ───────────────────────────────────────────────────────────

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


# ── Helpers ───────────────────────────────────────────────────────────────────

DEMO_DATA = {
    "patient_id":    "DEMO-001",
    "age":           54,
    "organ":         "liver",
    "comorbidities": ["hypertension", "mild_anemia"],
    "scan_metadata": {"resolution": "1.5mm", "modality": "CT"},
}


def _load_demo(orc: AgentOrchestrator, state: SimulationState) -> dict:
    """Load demo patient into state, return anatomy model."""
    profile = orc.run_input_agent(DEMO_DATA)
    anatomy = orc.run_anatomy_agent(profile)
    return anatomy


def _get_session(session_id: str = "DEMO") -> tuple[AgentOrchestrator, SimulationState]:
    store = get_session_store()
    state = store.get_or_create(session_id)
    orc = AgentOrchestrator(state)
    return orc, state


# ── Schemas ───────────────────────────────────────────────────────────────────

class SimulateRequest(BaseModel):
    x:           float = Field(..., ge=-10.0, le=10.0, description="X coordinate in model space")
    y:           float = Field(..., ge=-10.0, le=10.0, description="Y coordinate in model space")
    z:           float = Field(..., ge=-10.0, le=10.0, description="Z coordinate in model space")
    action_type: Optional[str] = Field("incision", pattern=r"^(incision|probe|biopsy|cauterize)$")
    patient_id:  Optional[str] = Field("DEMO-001", max_length=64)

    @field_validator("x", "y", "z")
    @classmethod
    def reject_non_finite(cls, v: float) -> float:
        if not math.isfinite(v):
            raise ValueError("Coordinate must be a finite number (no NaN or Inf)")
        return round(v, 6)


class PatientDataRequest(BaseModel):
    patient_id:    str        = Field(..., min_length=1, max_length=64)
    age:           int        = Field(..., ge=0, le=120)
    organ:         str        = Field(..., pattern=r"^(liver|brain|kidney)$")
    comorbidities: list[str]  = Field(default_factory=list)
    scan_metadata: dict       = Field(default_factory=dict)


# ── Root / health ─────────────────────────────────────────────────────────────

@app.get("/", include_in_schema=False)
def root():
    return {"status": "SurgiSim-3D API running", "version": "1.0.0", "docs": "/docs"}


@app.get("/health", tags=["monitoring"])
@app.get("/v1/health", tags=["monitoring"])
def health():
    """Health check for load balancers and container orchestrators."""
    store = get_session_store()
    return {
        "status":           "healthy",
        "version":          "1.0.0",
        "active_sessions":  store.count() if hasattr(store, "count") else -1,
        "request_id":       get_request_id(),
    }


# ── Patient endpoints ─────────────────────────────────────────────────────────

@app.get("/v1/patient/demo", tags=["patient"])
def get_demo_patient():
    """Load the demo patient and initialize the anatomy model."""
    store = get_session_store()
    state = SimulationState()
    orc = AgentOrchestrator(state)
    anatomy = _load_demo(orc, state)
    store.save("DEMO", state)

    return {
        **DEMO_DATA,
        "anatomy_model":        anatomy,
        "critical_zones":       anatomy["critical_zones"],
        "patient_risk_profile": state.patient_data.get("patient_risk_profile", {}),
        "status":               "loaded",
        "session_id":           state.session_id,
    }


# Keep legacy route for backward compatibility
@app.get("/patient/demo", include_in_schema=False)
def get_demo_patient_legacy():
    return get_demo_patient()


@app.post("/v1/patient/load", tags=["patient"])
def load_patient(data: PatientDataRequest):
    """Load a custom patient profile and initialize anatomy."""
    store = get_session_store()
    state = SimulationState()
    orc = AgentOrchestrator(state)
    profile = orc.run_input_agent(data.model_dump())
    anatomy = orc.run_anatomy_agent(profile)
    store.save(data.patient_id, state)

    return {
        "patient_id":    data.patient_id,
        "anatomy_model": anatomy,
        "session_id":    state.session_id,
        "status":        "loaded",
    }


# ── Simulate ──────────────────────────────────────────────────────────────────

@app.post("/v1/simulate", tags=["simulation"])
@app.post("/simulate", include_in_schema=False)  # legacy
def simulate_action(req: SimulateRequest):
    """
    Core endpoint — runs the full 7-agent pipeline for a surgical action.

    Pipeline: Simulation -> Risk -> Compliance -> Explanation -> Audit
    """
    orc, state = _get_session("DEMO")

    # Ensure anatomy is loaded
    if not state.anatomy_model:
        _load_demo(orc, state)

    log.info(
        "simulate",
        extra={
            "x": req.x, "y": req.y, "z": req.z,
            "action_type": req.action_type,
            "request_id":  get_request_id(),
        },
    )

    try:
        result = orc.run_full_pipeline(
            action={"x": req.x, "y": req.y, "z": req.z, "type": req.action_type},
            patient_id=req.patient_id,
        )
        result["request_id"] = get_request_id()
        return result
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        log.error("pipeline_error", extra={"error": str(exc), "request_id": get_request_id()})
        raise HTTPException(status_code=500, detail=f"Pipeline error: {str(exc)}")


# ── Audit log (paginated) ─────────────────────────────────────────────────────

@app.get("/v1/audit-log", tags=["audit"])
@app.get("/audit-log", include_in_schema=False)
def get_audit_log(
    page:     int = Query(1,   ge=1,  description="Page number (1-based)"),
    per_page: int = Query(50,  ge=1, le=200, description="Items per page"),
):
    """
    Return structured audit entries with pagination.
    Entries are returned most-recent-first.
    """
    _, state = _get_session("DEMO")

    # Only return full structured entries (not internal pipeline events)
    structured = [e for e in state.audit_log if "compliance_decision" in e]
    structured_desc = list(reversed(structured))   # most recent first

    total = len(structured_desc)
    start = (page - 1) * per_page
    end   = start + per_page
    page_items = structured_desc[start:end]

    return {
        "session_id":   state.session_id,
        "total_entries": total,
        "page":         page,
        "per_page":     per_page,
        "total_pages":  max(1, math.ceil(total / per_page)),
        "entries":      page_items,
    }


# ── Report ────────────────────────────────────────────────────────────────────

@app.get("/v1/report", tags=["report"])
@app.get("/report", include_in_schema=False)
def get_report():
    """Generate and return the post-simulation summary report."""
    orc, _ = _get_session("DEMO")
    return orc.generate_report()


# ── Reset ─────────────────────────────────────────────────────────────────────

@app.post("/v1/reset", tags=["session"])
@app.post("/reset", include_in_schema=False)
def reset_simulation():
    """Reset the demo session and reload the default patient."""
    store = get_session_store()
    state = SimulationState()
    orc = AgentOrchestrator(state)
    _load_demo(orc, state)
    store.save("DEMO", state)

    log.info("session_reset", extra={"new_session_id": state.session_id})
    return {"status": "reset", "session_id": state.session_id}


# ── Exception handlers ────────────────────────────────────────────────────────

@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    log.error(
        "unhandled_exception",
        extra={"path": str(request.url.path), "error": str(exc), "type": type(exc).__name__},
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "request_id": get_request_id()},
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=os.environ.get("HOST", "0.0.0.0"),
        port=int(os.environ.get("PORT", "8000")),
        reload=os.environ.get("RELOAD", "true").lower() == "true",
        workers=int(os.environ.get("WORKERS", "1")),
        log_config=None,  # Use our structured logger
    )
