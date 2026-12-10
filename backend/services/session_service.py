"""Session & simulation persistence service enforcing ownership and append-only audits."""
from __future__ import annotations

from typing import Any, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from core.state import SimulationState
from db.models import AuditEventModel, SimulationSessionModel
from db.repositories import AuditRepository, SessionRepository, UserRepository


class SessionService:
    """Coordinates ownership-validated session state and normalized audit persistence."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.users = UserRepository(db)
        self.sessions = SessionRepository(db)
        self.audits = AuditRepository(db)

    async def get_or_create_owned_state(
        self,
        *,
        session_id: str,
        owner_username: str,
        default_organ: str = "liver",
    ) -> tuple[SimulationSessionModel, SimulationState]:
        user = await self.users.get_by_username(owner_username)
        if user is None:
            raise ValueError(f"Unknown owner user: {owner_username}")

        model = await self.sessions.get_owned(session_id, user.id)
        if model is None:
            model = await self.sessions.create(
                session_id=session_id,
                owner_user_id=user.id,
                patient_reference=session_id,
                organ=default_organ,
            )

        state = SimulationState()
        state.session_id = model.id
        state.patient_data = dict(model.patient_profile or {})
        state.anatomy_model = dict(model.anatomy_snapshot or {})
        state.action_counter = model.action_counter
        state.high_risk_count = model.high_risk_count
        state.compliance_violations = model.compliance_violations

        _, audit_rows = await self.audits.list_for_session(model.id, offset=0, limit=1000)
        state.audit_log = [row.payload for row in audit_rows]
        return model, state

    async def sync_session_snapshot(
        self,
        model: SimulationSessionModel,
        state: SimulationState,
    ) -> None:
        model.patient_profile = dict(state.patient_data or {})
        model.anatomy_snapshot = dict(state.anatomy_model or {})
        if state.patient_data.get("patient_id"):
            model.patient_reference = str(state.patient_data["patient_id"])
        if state.patient_data.get("organ"):
            model.organ = str(state.patient_data["organ"])
        await self.db.flush()

    async def persist_pipeline_outcome(
        self,
        *,
        model: SimulationSessionModel,
        pipeline_result: dict[str, Any],
    ) -> AuditEventModel:
        action = pipeline_result["action"]
        arb = pipeline_result.get("arbitration") or {}
        qnx_tel = arb.get("qnx_telemetry") or {}

        action_id = pipeline_result["action_id"]
        action_num = int(pipeline_result["action_number"])
        corr_id = str(pipeline_result.get("correlation_id", action_id))

        await self.sessions.record_action_outcome(
            session_obj=model,
            action_id=action_id,
            action_number=action_num,
            action_type=str(action.get("type", "incision")),
            x=float(action["x"]),
            y=float(action["y"]),
            z=float(action["z"]),
            risk_score=float(pipeline_result["risk_score"]),
            risk_level=str(pipeline_result["risk_level"]),
            analytical_status=str(pipeline_result.get("analytical_status", pipeline_result["compliance_status"])),
            analytical_details={
                "component_risks": pipeline_result.get("component_risks", {}),
                "affected_structures": pipeline_result.get("affected_structures", []),
                "triggered_rules": pipeline_result.get("triggered_rules", []),
            },
            correlation_id=corr_id,
            qnx_decision_status=str(arb.get("qnx_outcome", "UNAVAILABLE")),
            policy_version=str(qnx_tel.get("policy_version", "1.0.0")),
            policy_sha256=str(qnx_tel.get("policy_sha256", "")),
            reason_codes=list(qnx_tel.get("reason_codes", [])),
            rule_ids=list(qnx_tel.get("applicable_rule_ids", [])),
            processing_duration_ns=int(qnx_tel.get("processing_duration_ns", 0)),
            deadline_met=bool(qnx_tel.get("deadline_met", False)),
            supervisor_health=str(qnx_tel.get("supervisor_health", "UNKNOWN")),
            final_decision=str(pipeline_result["compliance_status"]),
            can_proceed=bool(pipeline_result["can_proceed"]),
            fail_closed_triggered=bool(arb.get("fail_closed_triggered", False)),
            arbitration_reason=str(arb.get("arbitration_reason", "Analytical pipeline result")),
        )

        audit_entry = pipeline_result["audit_entry"]
        return await self.audits.append_event(
            event_id=str(audit_entry.get("entry_id")) if audit_entry.get("entry_id") else None,
            session_id=model.id,
            action_id=action_id,
            sequence_number=action_num,
            event_type="SIMULATION_ACTION_EVALUATED",
            correlation_id=corr_id,
            event_timestamp=str(audit_entry.get("timestamp", "")),
            payload=audit_entry,
        )

    async def get_audit_log(
        self,
        *,
        session_id: str,
        owner_username: str,
        page: int = 1,
        per_page: int = 50,
    ) -> dict[str, Any]:
        user = await self.users.get_by_username(owner_username)
        if user is None:
            raise ValueError(f"Unknown owner user: {owner_username}")
        model = await self.sessions.get_owned(session_id, user.id)
        if model is None:
            return {"total": 0, "entries": []}
        offset = max(0, (page - 1) * per_page)
        total, rows = await self.audits.list_for_session(model.id, offset=offset, limit=per_page)
        return {
            "total": total,
            "entries": [r.payload for r in rows],
        }

    async def delete_session(self, *, session_id: str, owner_username: str) -> bool:
        user = await self.users.get_by_username(owner_username)
        if user is None:
            raise ValueError(f"Unknown owner user: {owner_username}")
        return await self.sessions.delete_owned(session_id, user.id)
