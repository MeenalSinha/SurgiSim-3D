"""
SurgiSim-RT — FastAPI Application Entry Point (Phases 9–14 Integrated)
"""
from __future__ import annotations

import json
import math
from contextlib import asynccontextmanager
import time
from typing import Literal, Optional
import uuid

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from agents.orchestrator import AgentOrchestrator
from api.auth import router as auth_router
from core.arbitrator import DecisionArbitrator
from core.config import Settings, get_settings
from core.database import check_db_health, close_db, create_user, get_user, init_db
from core.logging import get_logger
from core.rbac import Permission, Role, UserContext, require_permission
from core.security import get_password_hash
from core.seeding import seed_production_data
from core.state import SimulationState
from db.engine import get_db_manager
from db.models import SimulationSessionModel
from db.repositories import OwnershipError
from middleware.rate_limit import RateLimitMiddleware
from middleware.request_id import RequestIDMiddleware, get_request_id
from qnx_bridge.client import QnxBridgeClient
from services.session_service import SessionService

log = get_logger("surgisim.api")


def _load_json_file(path) -> dict:
    if path and path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


async def _load_demo(orc: AgentOrchestrator, demo_data: dict) -> dict:
    profile = await orc.run_input_agent(demo_data)
    return await orc.run_anatomy_agent(profile)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    app.state.settings = settings
    app.state.demo_data = _load_json_file(settings.demo_patient_path)
    app.state.anatomy_library = _load_json_file(settings.anatomy_library_path)
    app.state.arbitrator = DecisionArbitrator()
    app.state.qnx_bridge = None

    log.info("SurgiSim-RT starting", extra={"version": "2.2.0", "env": settings.app_env})
    # Reset middleware rate-limit buckets on fresh lifespan start
    mw = app.middleware_stack
    while mw is not None:
        if isinstance(mw, RateLimitMiddleware):
            mw.reset()
        mw = getattr(mw, "app", None)
    await init_db(settings=settings, run_migrations=True)
    await seed_production_data(settings)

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

    mgr = get_db_manager()
    if mgr is not None:
        # Restore persistent replay high-water marks across restarts (P911-007)
        if app.state.qnx_bridge is not None:
            async with mgr.session() as sess:
                svc = SessionService(sess)
                hwm = await svc.sessions.get_action_high_water_marks()
                for sid, max_seq in hwm.items():
                    app.state.qnx_bridge.replay_cache.seed_session_sequence(sid, max_seq)

        # Pre-warm demo session only if admin account exists
        if await get_user(settings.bootstrap_admin_username):
            async with mgr.session() as sess:
                svc = SessionService(sess)
                model, state = await svc.get_or_create_owned_state(
                    session_id="DEMO", owner_username=settings.bootstrap_admin_username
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
    version="2.2.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

_boot_settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=_boot_settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)
app.add_middleware(
    RateLimitMiddleware,
    login_limit=_boot_settings.rate_limit_login_per_min,
    simulate_limit=_boot_settings.rate_limit_simulate_per_min,
    report_limit=_boot_settings.rate_limit_report_per_min,
    max_buckets=_boot_settings.rate_limit_max_buckets,
    trust_proxy_headers=_boot_settings.trust_proxy_headers,
    trusted_proxies=[p.strip() for p in _boot_settings.trusted_proxy_ips.split(",") if p.strip()],
)
app.add_middleware(RequestIDMiddleware)
app.include_router(auth_router, prefix="/v1")


@app.middleware("http")
async def security_headers_and_log(request: Request, call_next):
    start = time.monotonic()
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'"
    if _boot_settings.app_env in {"production", "staging"}:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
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


class CreateSessionRequest(BaseModel):
    session_id: str = Field(..., min_length=2, max_length=64)
    organ: str = Field("liver", pattern=r"^(liver|brain|kidney)$")
    age: int = Field(54, ge=0, le=120)
    comorbidities: list[str] = Field(default_factory=list)


class AdminCreateUserRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    password: str = Field(..., min_length=12, max_length=128)
    full_name: str = Field("", max_length=128)
    role: Literal["admin", "researcher", "auditor"] = "researcher"


class AdminUserStatusRequest(BaseModel):
    is_active: bool


# ── Health & Catalog Endpoints ────────────────────────────────────────────────

@app.get("/", include_in_schema=False)
def root():
    return {"status": "SurgiSim-RT API running", "version": "2.2.0"}


@app.get("/v1/health/live", tags=["monitoring"])
def health_liveness():
    return {"status": "alive", "liveness": "alive", "request_id": get_request_id()}


@app.get("/v1/health", tags=["monitoring"])
async def health(request: Request):
    db_ok = await check_db_health()
    mgr = get_db_manager()
    dialect = ("postgresql" if mgr.is_postgresql else "sqlite") if mgr else "uninitialized"
    bridge: Optional[QnxBridgeClient] = getattr(request.app.state, "qnx_bridge", None)
    settings: Settings = getattr(request.app.state, "settings", get_settings())

    qnx_info = (
        {
            "enabled": True,
            "connected": bridge.health.connected,
            "supervisor_health": bridge.health.supervisor_health,
            "policy_version": bridge.health.policy_version,
            "policy_sha256": bridge.health.policy_sha256,
            "last_reason_code": bridge.health.last_reason_code,
            "total_requests": bridge.health.total_requests,
            "total_failures": bridge.health.total_failures,
            "last_checked_utc": bridge.health.last_checked_utc,
            "probe_mode": "cached_bridge_state",
        }
        if bridge is not None
        else {
            "enabled": False,
            "connected": False,
            "supervisor_health": "DISABLED_BY_CONFIG",
            "mode": "disabled_by_config",
        }
    )

    qnx_ready = (not settings.qnx_bridge_enabled) or (
        bridge is not None and bridge.health.supervisor_health == "HEALTHY"
    )
    ready_for_supervised_sim = db_ok and qnx_ready
    strict_readiness_fail = (not db_ok) or (
        settings.app_env in {"production", "staging"} and not ready_for_supervised_sim
    )

    payload = {
        "status": "healthy" if ready_for_supervised_sim else "degraded" if db_ok else "unhealthy",
        "liveness": "alive",
        "readiness": "ready" if ready_for_supervised_sim else "degraded",
        "ready_for_supervised_simulation": ready_for_supervised_sim,
        "database": {"status": "healthy" if db_ok else "unavailable", "dialect": dialect},
        "qnx_bridge": qnx_info,
        "observability": {"audit_store": "append_only", "system_events": "append_only"},
        "request_id": get_request_id(),
    }
    if strict_readiness_fail:
        return JSONResponse(status_code=503, content=payload)
    return payload


@app.get("/v1/organs", tags=["anatomy"])
async def list_organs(
    request: Request,
    _user: UserContext = Depends(require_permission(Permission.SESSION_READ)),
):
    lib: dict = getattr(request.app.state, "anatomy_library", {})
    organs = []
    for organ_id, info in lib.items():
        zones = info.get("zones", info.get("critical_zones", []))
        corridors = info.get("corridors", info.get("safe_corridors", []))
        organs.append({
            "id": organ_id,
            "name": info.get("name", organ_id.title()),
            "dimensions": info.get("dimensions", {}),
            "zone_count": len(zones),
            "safe_corridors": corridors,
            "synthetic": True,
        })
    return {"organs": organs, "coordinate_frame": "organ_local_cartesian"}


# ── Session & Patient Endpoints ───────────────────────────────────────────────

@app.get("/v1/sessions", tags=["session"])
async def list_sessions(
    user: UserContext = Depends(require_permission(Permission.SESSION_READ)),
):
    mgr = get_db_manager()
    if mgr is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    allow_any = user.role in {Role.ADMIN, Role.AUDITOR}
    async with mgr.session() as sess:
        svc = SessionService(sess)
        sessions = await svc.list_sessions_for_user(username=user.username, allow_any=allow_any)
        return {"sessions": sessions}


@app.post("/v1/sessions", tags=["session"])
async def create_session(
    req: CreateSessionRequest,
    request: Request,
    user: UserContext = Depends(require_permission(Permission.SESSION_CREATE)),
):
    mgr = get_db_manager()
    if mgr is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    settings: Settings = request.app.state.settings
    try:
        async with mgr.session() as sess:
            svc = SessionService(sess)
            existing = await svc.sessions.get_by_id_for_read(req.session_id, user.user_id, allow_any=False)
            if existing is not None:
                raise HTTPException(status_code=409, detail="Session ID already exists")
            model, state = await svc.get_or_create_owned_state(
                session_id=req.session_id, owner_username=user.username, default_organ=req.organ
            )
            orc = AgentOrchestrator(state, settings=settings)
            profile = await orc.run_input_agent({
                "patient_id": req.session_id,
                "age": req.age,
                "organ": req.organ,
                "comorbidities": req.comorbidities,
                "scan_metadata": {"source": "synthetic_research_profile"},
            })
            anatomy = await orc.run_anatomy_agent(profile)
            await svc.sync_session_snapshot(model, state)
            await svc.system_events.record(
                source="backend",
                severity="INFO",
                event_type="SESSION_CREATED",
                correlation_id=get_request_id(),
                actor_username=user.username,
                details={"session_id": req.session_id, "organ": req.organ},
            )
            await sess.commit()
            return {"session_id": req.session_id, "organ": req.organ, "anatomy_model": anatomy}
    except OwnershipError as exc:
        raise HTTPException(status_code=403, detail="Access denied") from exc


@app.get("/v1/sessions/{session_id}", tags=["session"])
async def get_session_detail(
    session_id: str,
    user: UserContext = Depends(require_permission(Permission.SESSION_READ)),
):
    mgr = get_db_manager()
    if mgr is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    allow_any = user.role in {Role.ADMIN, Role.AUDITOR}
    try:
        async with mgr.session() as sess:
            svc = SessionService(sess)
            model = await svc.sessions.get_by_id_for_read(session_id, user.user_id, allow_any=allow_any)
            if model is None:
                raise HTTPException(status_code=404, detail="Session not found")
            return {
                "session_id": model.id,
                "patient_id": model.patient_reference,
                "organ": model.organ,
                "status": model.status,
                "patient_profile": model.patient_profile,
                "anatomy_model": model.anatomy_snapshot,
                "action_counter": model.action_counter,
            }
    except OwnershipError as exc:
        raise HTTPException(status_code=403, detail="Access denied") from exc


@app.get("/v1/patient/demo", tags=["patient"])
async def get_demo_patient(
    request: Request,
    _user: UserContext = Depends(require_permission(Permission.SESSION_READ)),
):
    settings: Settings = request.app.state.settings
    demo_data: dict = request.app.state.demo_data
    orc = AgentOrchestrator(SimulationState(), settings=settings)
    anatomy = await _load_demo(orc, demo_data)
    return {**demo_data, "anatomy_model": anatomy, "session_id": "DEMO"}


@app.post("/v1/patient/load", tags=["patient"])
async def load_patient(
    data: PatientDataRequest,
    request: Request,
    user: UserContext = Depends(require_permission(Permission.SESSION_CREATE)),
):
    mgr = get_db_manager()
    if mgr is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    settings: Settings = request.app.state.settings
    try:
        async with mgr.session() as sess:
            svc = SessionService(sess)
            model, state = await svc.get_or_create_owned_state(
                session_id=data.patient_id, owner_username=user.username, default_organ=data.organ
            )
            orc = AgentOrchestrator(state, settings=settings)
            profile = await orc.run_input_agent(data.model_dump())
            anatomy = await orc.run_anatomy_agent(profile)
            await svc.sync_session_snapshot(model, state)
            await sess.commit()
            return {"patient_id": data.patient_id, "anatomy_model": anatomy, "status": "loaded"}
    except OwnershipError as exc:
        raise HTTPException(status_code=403, detail="Access denied") from exc


@app.post("/v1/simulate", tags=["simulation"])
async def simulate_action(
    req: SimulateRequest,
    request: Request,
    user: UserContext = Depends(require_permission(Permission.SIMULATE_EXECUTE)),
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
                session_id=session_id, owner_username=user.username
            )
            if bridge is not None:
                hwm = await svc.sessions.get_action_high_water_marks()
                if session_id in hwm:
                    bridge.replay_cache.seed_session_sequence(session_id, hwm[session_id])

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
            await svc.system_events.record(
                source="backend",
                severity="WARNING" if not result["can_proceed"] else "INFO",
                event_type="SIMULATION_DECISION_COMMITTED",
                correlation_id=str(result["correlation_id"]),
                actor_username=user.username,
                details={
                    "session_id": session_id,
                    "action_id": result["action_id"],
                    "final_decision": result["compliance_status"],
                    "can_proceed": result["can_proceed"],
                },
            )
            await sess.commit()
            return result
    except OwnershipError as exc:
        raise HTTPException(status_code=403, detail="Access denied") from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        log.error("pipeline_or_db_error", extra={"error": str(exc)})
        raise HTTPException(status_code=503, detail="Simulation persistence failed") from exc


# ── Audit, Reconstruction & Reporting Endpoints ───────────────────────────────

@app.get("/v1/audit-log", tags=["audit"])
async def get_audit_log(
    patient_id: str = "DEMO",
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
    user: UserContext = Depends(require_permission(Permission.AUDIT_READ)),
):
    mgr = get_db_manager()
    if mgr is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    allow_any = user.role in {Role.ADMIN, Role.AUDITOR}
    try:
        async with mgr.session() as sess:
            svc = SessionService(sess)
            return await svc.get_audit_log(
                session_id=patient_id,
                owner_username=user.username,
                allow_any=allow_any,
                page=page,
                per_page=per_page,
            )
    except OwnershipError as exc:
        raise HTTPException(status_code=403, detail="Access denied") from exc


@app.get("/v1/audit/reconstruct/{correlation_id}", tags=["observability"])
async def reconstruct_action(
    correlation_id: str,
    user: UserContext = Depends(require_permission(Permission.AUDIT_READ)),
):
    if not correlation_id or len(correlation_id) > 64 or any(ord(c) < 32 for c in correlation_id):
        raise HTTPException(status_code=400, detail="Invalid correlation_id format")
    mgr = get_db_manager()
    if mgr is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    async with mgr.session() as sess:
        svc = SessionService(sess)
        trace = await svc.audits.reconstruct_by_correlation_id(correlation_id)
        has_any_events = bool(trace["audit_events"] or trace["system_events"] or trace["action"])
        if trace["session"] is None and not has_any_events:
            raise HTTPException(status_code=404, detail="Correlation trace not found")
        if trace["session"] is None:
            if user.role not in {Role.ADMIN, Role.AUDITOR}:
                raise HTTPException(status_code=403, detail="Access denied")
        elif user.role not in {Role.ADMIN, Role.AUDITOR} and trace["session"]["owner_user_id"] != user.user_id:
            raise HTTPException(status_code=403, detail="Access denied")
        return trace


@app.get("/v1/system-events", tags=["observability"])
async def list_system_events(
    source: Optional[str] = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
    _user: UserContext = Depends(require_permission(Permission.SYSTEM_DIAGNOSTICS)),
):
    mgr = get_db_manager()
    if mgr is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    async with mgr.session() as sess:
        svc = SessionService(sess)
        total, rows = await svc.system_events.list_events(
            source=source, offset=(page - 1) * per_page, limit=per_page
        )
        return {
            "total": total,
            "events": [
                {
                    "id": r.id,
                    "source": r.source,
                    "severity": r.severity,
                    "event_type": r.event_type,
                    "correlation_id": r.correlation_id,
                    "actor_username": r.actor_username,
                    "details": r.details,
                    "created_at": r.created_at.isoformat(),
                }
                for r in rows
            ],
        }


@app.get("/v1/report", tags=["report"])
async def get_report(
    patient_id: str = "DEMO",
    user: UserContext = Depends(require_permission(Permission.REPORT_EXPORT)),
):
    mgr = get_db_manager()
    if mgr is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    allow_any = user.role in {Role.ADMIN, Role.AUDITOR}
    try:
        async with mgr.session() as sess:
            svc = SessionService(sess)
            report = await svc.generate_durable_report(
                session_id=patient_id, username=user.username, allow_any=allow_any
            )
            if report is None:
                raise HTTPException(status_code=404, detail="Session not found")
            return report
    except OwnershipError as exc:
        raise HTTPException(status_code=403, detail="Access denied") from exc


@app.post("/v1/reset", tags=["session"])
async def reset_simulation(
    request: Request,
    patient_id: str = "DEMO",
    user: UserContext = Depends(require_permission(Permission.SESSION_CREATE)),
):
    mgr = get_db_manager()
    if mgr is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    settings: Settings = request.app.state.settings
    try:
        async with mgr.session() as sess:
            svc = SessionService(sess)
            await svc.delete_session(session_id=patient_id, owner_username=user.username)
            # If the prior session had immutable audit_events, delete_session soft-deleted it so
            # its primary key remains in simulation_sessions. Check before creating; if still present,
            # mint a fresh reset session ID so append-only history is preserved without PK collision.
            existing = await sess.get(SimulationSessionModel, patient_id)
            target_id = patient_id if existing is None else f"{patient_id}-RESET-{uuid.uuid4().hex[:8].upper()}"
            model, state = await svc.get_or_create_owned_state(
                session_id=target_id, owner_username=user.username
            )
            orc = AgentOrchestrator(state, settings=settings)
            await _load_demo(orc, request.app.state.demo_data)
            await svc.sync_session_snapshot(model, state)
            await sess.commit()
            return {"status": "reset", "session_id": target_id, "archived_session_id": patient_id if existing is not None else None}
    except OwnershipError as exc:
        raise HTTPException(status_code=403, detail="Access denied") from exc


@app.delete("/v1/sessions/{session_id}", tags=["session"])
async def delete_session_endpoint(
    session_id: str,
    user: UserContext = Depends(require_permission(Permission.SESSION_DELETE)),
):
    mgr = get_db_manager()
    if mgr is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    try:
        async with mgr.session() as sess:
            svc = SessionService(sess)
            deleted = await svc.delete_session(session_id=session_id, owner_username=user.username)
            await sess.commit()
            if not deleted:
                raise HTTPException(status_code=404, detail="Session not found")
            return {"status": "deleted", "session_id": session_id}
    except OwnershipError as exc:
        raise HTTPException(status_code=403, detail="Access denied") from exc


# ── Admin User Management Endpoints ───────────────────────────────────────────

@app.get("/v1/admin/users", tags=["admin"])
async def admin_list_users(
    _admin: UserContext = Depends(require_permission(Permission.USER_MANAGE)),
):
    mgr = get_db_manager()
    if mgr is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    async with mgr.session() as sess:
        rows = await SessionService(sess).users.list_all()
        return {
            "users": [
                {
                    "id": u.id,
                    "username": u.username,
                    "full_name": u.full_name,
                    "role": u.role,
                    "is_active": u.is_active,
                }
                for u in rows
            ]
        }


@app.post("/v1/admin/users", status_code=201, tags=["admin"])
async def admin_create_user(
    req: AdminCreateUserRequest,
    admin: UserContext = Depends(require_permission(Permission.USER_MANAGE)),
):
    mgr = get_db_manager()
    if mgr is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    if await get_user(req.username):
        raise HTTPException(status_code=409, detail="Username already exists")
    await create_user(
        username=req.username,
        hashed_password=get_password_hash(req.password),
        full_name=req.full_name,
        role=req.role,
    )
    async with mgr.session() as sess:
        await SessionService(sess).system_events.record(
            source="auth",
            severity="INFO",
            event_type="ADMIN_USER_CREATED",
            correlation_id=get_request_id(),
            actor_username=admin.username,
            details={"created_username": req.username, "role": req.role},
        )
        await sess.commit()
    return {"username": req.username, "role": req.role, "is_active": True}


@app.patch("/v1/admin/users/{username}/status", tags=["admin"])
async def admin_update_user_status(
    username: str,
    req: AdminUserStatusRequest,
    admin: UserContext = Depends(require_permission(Permission.USER_MANAGE)),
):
    if username == admin.username and not req.is_active:
        raise HTTPException(status_code=409, detail="Cannot deactivate your own administrator account")
    mgr = get_db_manager()
    if mgr is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    async with mgr.session() as sess:
        svc = SessionService(sess)
        target = await svc.users.get_by_username(username)
        if target is None:
            raise HTTPException(status_code=404, detail="User not found")
        if target.role == "admin" and target.is_active and not req.is_active:
            all_users = await svc.users.list_all()
            active_admins = [u for u in all_users if u.role == "admin" and u.is_active]
            if len(active_admins) <= 1:
                raise HTTPException(status_code=409, detail="Cannot deactivate the last active administrator")
        updated = await svc.users.set_active(username, req.is_active)
        await svc.system_events.record(
            source="auth",
            severity="WARNING",
            event_type="ADMIN_USER_STATUS_CHANGED",
            correlation_id=get_request_id(),
            actor_username=admin.username,
            details={"target_username": username, "is_active": req.is_active},
        )
        await sess.commit()
        return {"username": updated.username, "is_active": updated.is_active}


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    log.error("unhandled_exception", extra={"error": str(exc)})
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=_boot_settings.api_host, port=_boot_settings.api_port, reload=True)
