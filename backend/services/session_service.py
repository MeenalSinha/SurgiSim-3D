"""Session & simulation persistence service enforcing ownership and append-only audits."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from core.state import SimulationState
from db.models import AuditEventModel, SimulationSessionModel
from db.repositories import (
    AuditRepository,
    SessionRepository,
    SystemEventRepository,
    UserRepository,
)


class SessionService:
    """Coordinates ownership-validated session state, durable reporting, and append-only audit persistence."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.users = UserRepository(db)
        self.sessions = SessionRepository(db)
        self.audits = AuditRepository(db)
        self.system_events = SystemEventRepository(db)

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
            existing_deleted = await self.db.get(SimulationSessionModel, session_id)
            if existing_deleted is not None:
                if existing_deleted.owner_user_id != user.id:
                    from db.repositories import OwnershipError
                    raise OwnershipError(f"User {user.id} does not own session {session_id}")
                raise ValueError(f"Session '{session_id}' has been archived/deleted; create a new session.")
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
            policy_version=(str(qnx_tel["policy_version"]) if qnx_tel.get("policy_version") else None),
            policy_sha256=(str(qnx_tel["policy_sha256"]) if qnx_tel.get("policy_sha256") else None),
            reason_codes=list(qnx_tel.get("reason_codes", [])),
            rule_ids=list(qnx_tel.get("applicable_rule_ids", [])),
            processing_duration_ns=(
                int(qnx_tel["processing_duration_ns"])
                if qnx_tel.get("processing_duration_ns") is not None
                else None
            ),
            deadline_met=(
                bool(qnx_tel["deadline_met"])
                if qnx_tel.get("deadline_met") is not None
                else None
            ),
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
        allow_any: bool = False,
        page: int = 1,
        per_page: int = 50,
    ) -> dict[str, Any]:
        user = await self.users.get_by_username(owner_username)
        if user is None:
            raise ValueError(f"Unknown owner user: {owner_username}")
        model = await self.sessions.get_by_id_for_read(session_id, user.id, allow_any=allow_any)
        if model is None:
            return {"total": 0, "entries": []}
        offset = max(0, (page - 1) * per_page)
        total, rows = await self.audits.list_for_session(model.id, offset=offset, limit=per_page)
        return {
            "total": total,
            "entries": [
                {
                    **r.payload,
                    "event_id": r.event_id,
                    "sequence_number": r.sequence_number,
                    "correlation_id": r.correlation_id,
                    "event_type": r.event_type,
                }
                for r in rows
            ],
        }

    async def list_sessions_for_user(
        self, *, username: str, allow_any: bool = False
    ) -> list[dict[str, Any]]:
        user = await self.users.get_by_username(username)
        if user is None:
            raise ValueError(f"Unknown user: {username}")
        rows = await self.sessions.list_for_owner(user.id, allow_any=allow_any)
        return [
            {
                "session_id": r.id,
                "owner_user_id": r.owner_user_id,
                "patient_reference": r.patient_reference,
                "organ": r.organ,
                "status": r.status,
                "action_counter": r.action_counter,
                "high_risk_count": r.high_risk_count,
                "compliance_violations": r.compliance_violations,
                "created_at": r.created_at.isoformat(),
                "updated_at": r.updated_at.isoformat(),
            }
            for r in rows
        ]

    async def generate_durable_report(
        self, *, session_id: str, username: str, allow_any: bool = False
    ) -> Optional[dict[str, Any]]:
        """Reconstruct durable simulation report directly from persisted database tables."""
        user = await self.users.get_by_username(username)
        if user is None:
            raise ValueError(f"Unknown user: {username}")
        model = await self.sessions.get_by_id_for_read(session_id, user.id, allow_any=allow_any)
        if model is None:
            return None

        action_tuples = await self.sessions.list_actions_for_session(model.id)
        total_audits, audit_rows = await self.audits.list_for_session(model.id, offset=0, limit=5000)

        history = []
        qnx_counts = {"ALLOW": 0, "FLAG": 0, "BLOCK": 0, "UNAVAILABLE": 0, "DEADLINE_MISS": 0}
        telemetry_missing_count = 0
        latest_policy_ver: Optional[str] = None
        latest_policy_sha: Optional[str] = None
        latest_sup_health = "UNKNOWN"
        approved_count = 0
        flagged_count = 0
        blocked_count = 0
        risk_scores: list[float] = []

        for act, aa, qd, fa in action_tuples:
            qnx_status = qd.decision_status if qd is not None else "UNAVAILABLE"
            qnx_counts[qnx_status] = qnx_counts.get(qnx_status, 0) + 1
            if qd is None or qd.processing_duration_ns is None or qd.deadline_met is None:
                telemetry_missing_count += 1
            if qd is not None:
                if qd.decision_status != "UNAVAILABLE" and qd.deadline_met is False:
                    qnx_counts["DEADLINE_MISS"] += 1
                if qd.policy_version:
                    latest_policy_ver = qd.policy_version
                if qd.policy_sha256:
                    latest_policy_sha = qd.policy_sha256
                latest_sup_health = qd.supervisor_health

            if aa is not None:
                risk_scores.append(float(aa.risk_score))

            final_dec = fa.final_decision if fa is not None else "UNKNOWN"
            if final_dec in {"APPROVED", "ADVISORY"}:
                approved_count += 1
            elif final_dec == "FLAGGED":
                flagged_count += 1
            elif final_dec in {"BLOCKED", "FAIL_CLOSED"}:
                blocked_count += 1

            history.append({
                "action_id": act.id,
                "action_number": act.action_number,
                "action_type": act.action_type,
                "coordinates": {"x": act.x, "y": act.y, "z": act.z},
                "proposed_at": act.proposed_at.isoformat(),
                "analytical_risk_score": aa.risk_score if aa is not None else None,
                "analytical_risk_level": aa.risk_level if aa is not None else None,
                "analytical_compliance": aa.compliance_status if aa is not None else None,
                "qnx_outcome": qnx_status,
                "qnx_duration_ns": qd.processing_duration_ns if qd is not None else None,
                "qnx_deadline_met": qd.deadline_met if qd is not None else None,
                "telemetry_available": bool(
                    qd is not None and qd.processing_duration_ns is not None and qd.deadline_met is not None
                ),
                "correlation_id": qd.correlation_id if qd is not None else None,
                "final_decision": final_dec,
                "can_proceed": fa.can_proceed if fa is not None else False,
            })

        total_act = len(action_tuples)
        avg_risk = round(sum(risk_scores) / len(risk_scores), 4) if risk_scores else None
        peak_risk = round(max(risk_scores), 4) if risk_scores else None
        violation_rate = round(blocked_count / total_act, 4) if total_act > 0 else 0.0
        if total_act == 0:
            safety_summary = "IDLE — No simulated actions recorded in this session."
        elif blocked_count > 0 or violation_rate > 0.25:
            safety_summary = f"POOR — {blocked_count} blocked/fail-closed action(s) recorded."
        elif flagged_count > 0:
            safety_summary = f"MARGINAL — {flagged_count} action(s) flagged for surgical caution."
        else:
            safety_summary = "GOOD — All recorded simulated actions remained within configured bounds."

        return {
            "report_schema_version": "2.1.0",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "data_source": "persistent_database",
            "requested_by": username,
            "session_summary": {
                "session_id": model.id,
                "owner_user_id": model.owner_user_id,
                "patient_reference": model.patient_reference,
                "organ": model.organ,
                "status": model.status,
                "created_at": model.created_at.isoformat(),
                "updated_at": model.updated_at.isoformat(),
            },
            "session_id": model.id,
            "patient_id": model.patient_reference,
            "organ": model.organ,
            "total_actions": total_act,
            "high_risk_actions": model.high_risk_count,
            "compliance_violations": model.compliance_violations,
            "action_history": history,
            "qnx_summary": {
                "supervisor_health": latest_sup_health,
                "policy_version": latest_policy_ver or "unavailable",
                "policy_sha256": latest_policy_sha or "unavailable",
                "total_evaluations": total_act,
                "allow_count": qnx_counts["ALLOW"],
                "flag_count": qnx_counts["FLAG"],
                "block_count": qnx_counts["BLOCK"],
                "communication_failures": qnx_counts["UNAVAILABLE"],
                "deadline_misses": qnx_counts["DEADLINE_MISS"],
                "telemetry_missing_count": telemetry_missing_count,
            },
            "audit_summary": {
                "total_events": total_audits,
                "correlation_ids": [r.correlation_id for r in audit_rows],
            },
            "summary": {
                "session_id": model.id,
                "total_actions": total_act,
                "actions_approved": approved_count,
                "actions_flagged": flagged_count,
                "actions_blocked": blocked_count,
                "average_risk_score": avg_risk,
                "peak_risk_score": peak_risk,
                "compliance_violation_rate": violation_rate,
                "safety_summary": safety_summary,
            },
            "improvement_suggestions": (
                ["Review critical anatomical zones and QNX supervisor blocks before proceeding."]
                if blocked_count > 0
                else ["All recorded actions remained within configured safety bounds."]
            ),
            "agents_active": [
                "InputAgent", "AnatomyAgent", "SimulationAgent",
                "RiskAnalysisAgent", "ComplianceGuardrailAgent",
                "ExplainabilityAgent", "AuditAgent",
            ],
        }

    async def delete_session(self, *, session_id: str, owner_username: str) -> bool:
        user = await self.users.get_by_username(owner_username)
        if user is None:
            raise ValueError(f"Unknown owner user: {owner_username}")
        return await self.sessions.delete_owned(session_id, user.id)
