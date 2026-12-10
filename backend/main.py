"""
SurgiSim-RT — FastAPI Application Entry Point (Phases 9–11 Integrated)
"""
from __future__ import annotations

import json
import math
from contextlib import asynccontextmanager
import time
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from agents.orchestrator import AgentOrchestrator
from api.auth import get_current_user, router as auth_router
from core.arbitrator import DecisionArbitrator
from core.config import Settings, get_settings
from core.database import check_db_health, close_db, init_db
from core.logging import get_logger
from core.seeding import seed_production_data
from core.state import SimulationState
from db.engine import get_db_manager
from db.repositories import OwnershipError
from middleware.rate_limit import RateLimitMiddleware
from middleware.request_id import RequestIDMiddleware, get_request_id
from qnx_bridge.client import QnxBridgeClient
from services.session_service import SessionService

log = get_logger("surgisim.api")


def _load_demo_data(settings: Settings) -> dict:
    if settings.demo_patient_path and settings.demo_patient_path.exists():
        return json.loads(settings.demo_patient_path.read_text(encoding="utf-8"))
    return {}


async def _load_demo(orc: AgentOrchestrator, demo_data: dict) -> dict:
    profile = await orc.run_input_agent(demo_data)
    return await orc.run_anatomy_agent(profile)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    app.state.settings = settings
    app.state.demo_data = _load_demo_data(settings)
    app.state.arbitrator = DecisionArbitrator()
    app.state.qnx_bridge = None

    log.info("SurgiSim-RT starting", extra={"version": "2.0.0", "env": settings.app_env})
    await init_db(settings=settings, run_migrations=True)
    await seed_production_data()

    if settings.qnx_bridge_enabled:
        hmac_bytes = (
            settings.qnx_ipc_hmac_key.get_secret_value().encode("utf-8")
            if settings.qnx_ipc_hmac_key is not None
            else None
        )
        app.state.qnx_bridge = QnxBridgeClient(
            host=settings.qnx_gateway_host,
            port=settings.qnx_gateway_port,
            hmac_key=hmac_bytes,
            connect_timeout_ms=settings.qnx_connect_timeout_ms,
            request_timeout_ms=settings.qnx_request_timeout_ms,
            max_message_bytes=settings.qnx_max_message_bytes,
            reconnect_backoff_ms=settings.qnx_reconnect_backoff_ms,
            replay_cache_capacity=settings.qnx_replay_cache_capacity,
            expected_policy_version=settings.qnx_expected_policy_version,
            expected_policy_sha256=settings.qnx_expected_policy_sha256,
        )

    # Pre-warm demo session under admin owner
    mgr = get_db_manager()
    if mgr is not None:
        async with mgr.session() as sess:
            svc = SessionService(sess)
            model, state = await svc.get_or_create_owned_state(
                session_id="DEMO", owner_username="admin"
            )
            orc = AgentOrchestrator(state, settings=settings)
            await _load_demo(orc, app.state.demo_data)
            await svc.sync_session_snapshot(model, state)
            await sess.commit()
            log.info("Demo session pre-warmed")

    yield

    if app.state.qnx_bridge is not None:
        await app.state.qnx_bridge.close()
    await close_db()
    log.info("SurgiSim-RT shut down cleanly")


app = FastAPI(
    title="SurgiSim-RT API",
    description="Real-time surgical simulation & QNX safety supervision research platform",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

_boot_settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=_boot_settings.cors_origin_list,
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
            "method": request.method,
            "path": request.url.path,
            "status": response.status_code,
            "duration_ms": duration_ms,
            "request_id": get_request_id(),
        },
    )
    return response


# ── Schemas ───────────────────────────────────────────────────────────────────

class SimulateRequest(BaseModel):
    x: float = Field(..., ge=-10.0, le=10.0)
    y: float = Field(..., ge=-10.0, le=10.0)
    z: float = Field(..., ge=-10.0, le=10.0)
    action_type: Optional[str] = Field("incision", pattern=r"^(incision|probe|biopsy|cauterize)$")
    patient_id: Optional[str] = Field("DEMO", max_length=64)

    @field_validator("x", "y", "z")
    @classmethod
    def reject_non_finite(cls, v: float) -> float:
        if not math.isfinite(v):
            raise ValueError("Coordinate must be finite")
        return round(v, 6)


class PatientDataRequest(BaseModel):
    patient_id: str = Field(..., min_length=1, max_length=64)
    age: int = Field(..., ge=0, le=120)
    organ: str = Field(..., pattern=r"^(liver|brain|kidney)$")
    comorbidities: list[str] = Field(default_factory=list)
    scan_metadata: dict = Field(default_factory=dict)


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/", include_in_schema=False)
def root():
    return {"status": "SurgiSim-RT API running", "version": "2.0.0"}


@app.get("/v1/health", tags=["monitoring"])
async def health(request: Request):
    db_ok = await check_db_health()
    bridge: Optional[QnxBridgeClient] = getattr(request.app.state, "qnx_bridge", None)
    qnx_info = (
        {
            "enabled": True,
            "connected": bridge.health.connected,
            "supervisor_health": bridge.health.supervisor_health,
            "last_reason_code": bridge.health.last_reason_code,
        }
        if bridge is not None
        else {"enabled": False}
    )
    return {
        "status": "healthy" if db_ok else "degraded",
        "database": "healthy" if db_ok else "unavailable",
        "qnx_bridge": qnx_info,
        "request_id": get_request_id(),
    }


@app.get("/v1/patient/demo", tags=["patient"])
async def get_demo_patient(request: Request):
    settings: Settings = request.app.state.settings
    demo_data: dict = request.app.state.demo_data
    orc = AgentOrchestrator(SimulationState(), settings=settings)
    anatomy = await _load_demo(orc, demo_data)
    return {**demo_data, "anatomy_model": anatomy, "session_id": "DEMO"}


@app.post("/v1/patient/load", tags=["patient"])
async def load_patient(
    data: PatientDataRequest,
    request: Request,
    current_user: str = Depends(get_current_user),
):
    mgr = get_db_manager()
    if mgr is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    settings: Settings = request.app.state.settings
    try:
        async with mgr.session() as sess:
            svc = SessionService(sess)
            model, state = await svc.get_or_create_owned_state(
                session_id=data.patient_id, owner_username=current_user, default_organ=data.organ
            )
            orc = AgentOrchestrator(state, settings=settings)
            profile = await orc.run_input_agent(data.model_dump())
            anatomy = await orc.run_anatomy_agent(profile)
            await svc.sync_session_snapshot(model, state)
            await sess.commit()
            return {"patient_id": data.patient_id, "anatomy_model": anatomy, "status": "loaded"}
    except OwnershipError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@app.post("/v1/simulate", tags=["simulation"])
async def simulate_action(
    req: SimulateRequest,
    request: Request,
    current_user: str = Depends(get_current_user),
):
    mgr = get_db_manager()
    if mgr is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    settings: Settings = request.app.state.settings
    session_id = req.patient_id or "DEMO"
    bridge: Optional[QnxBridgeClient] = getattr(request.app.state, "qnx_bridge", None)
    arbitrator: DecisionArbitrator = getattr(request.app.state, "arbitrator", DecisionArbitrator())

    try:
        async with mgr.session() as sess:
            svc = SessionService(sess)
            model, state = await svc.get_or_create_owned_state(
                session_id=session_id, owner_username=current_user
            )
            orc = AgentOrchestrator(
                state,
                settings=settings,
                qnx_bridge=bridge,
                arbitrator=arbitrator,
                require_qnx=settings.qnx_bridge_enabled,
            )
            if not state.anatomy_model:
                if session_id == "DEMO":
                    await _load_demo(orc, request.app.state.demo_data)
                else:
                    raise HTTPException(status_code=400, detail="Load patient first")

            result = await orc.run_full_pipeline(
                action={"x": req.x, "y": req.y, "z": req.z, "type": req.action_type},
                patient_id=session_id,
            )
            await svc.sync_session_snapshot(model, state)
            await svc.persist_pipeline_outcome(model=model, pipeline_result=result)
            await sess.commit()
            return result
    except OwnershipError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        log.error("pipeline_or_db_error", extra={"error": str(exc)})
        raise HTTPException(status_code=503, detail=f"Simulation persistence failed: {exc}") from exc


@app.get("/v1/audit-log", tags=["audit"])
async def get_audit_log(
    patient_id: str = "DEMO",
    page: int = 1,
    per_page: int = 50,
    current_user: str = Depends(get_current_user),
):
    mgr = get_db_manager()
    if mgr is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    try:
        async with mgr.session() as sess:
            svc = SessionService(sess)
            return await svc.get_audit_log(
                session_id=patient_id, owner_username=current_user, page=page, per_page=per_page
            )
    except OwnershipError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@app.get("/v1/report", tags=["report"])
async def get_report(
    request: Request,
    patient_id: str = "DEMO",
    current_user: str = Depends(get_current_user),
):
    mgr = get_db_manager()
    if mgr is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    settings: Settings = request.app.state.settings
    try:
        async with mgr.session() as sess:
            svc = SessionService(sess)
            _, state = await svc.get_or_create_owned_state(
                session_id=patient_id, owner_username=current_user
            )
            orc = AgentOrchestrator(state, settings=settings)
            return orc.generate_report()
    except OwnershipError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@app.post("/v1/reset", tags=["session"])
async def reset_simulation(
    request: Request,
    patient_id: str = "DEMO",
    current_user: str = Depends(get_current_user),
):
    mgr = get_db_manager()
    if mgr is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    settings: Settings = request.app.state.settings
    try:
        async with mgr.session() as sess:
            svc = SessionService(sess)
            await svc.delete_session(session_id=patient_id, owner_username=current_user)
            model, state = await svc.get_or_create_owned_state(
                session_id=patient_id, owner_username=current_user
            )
            orc = AgentOrchestrator(state, settings=settings)
            await _load_demo(orc, request.app.state.demo_data)
            await svc.sync_session_snapshot(model, state)
            await sess.commit()
            return {"status": "reset", "session_id": patient_id}
    except OwnershipError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@app.delete("/v1/sessions/{session_id}", tags=["session"])
async def delete_session_endpoint(
    session_id: str,
    current_user: str = Depends(get_current_user),
):
    mgr = get_db_manager()
    if mgr is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    try:
        async with mgr.session() as sess:
            svc = SessionService(sess)
            deleted = await svc.delete_session(session_id=session_id, owner_username=current_user)
            await sess.commit()
            if not deleted:
                raise HTTPException(status_code=404, detail="Session not found")
            return {"status": "deleted", "session_id": session_id}
    except OwnershipError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    log.error("unhandled_exception", extra={"error": str(exc)})
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=_boot_settings.api_host, port=_boot_settings.api_port, reload=True)
