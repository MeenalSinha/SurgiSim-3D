"""Repository layer for users, ownership-enforced sessions, and append-only audit events."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
import uuid

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import (
    AnalyticalAssessmentModel,
    AuditEventModel,
    FinalArbitrationResultModel,
    ProposedActionModel,
    QnxDecisionModel,
    SimulationSessionModel,
    SystemEventModel,
    UserModel,
)


class OwnershipError(PermissionError):
    """Raised when a user attempts to access or modify a session they do not own."""


class DuplicateEventError(ValueError):
    """Raised when an append-only audit event duplicates an existing event_id or sequence."""


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._db = session

    async def get_by_username(self, username: str) -> Optional[UserModel]:
        res = await self._db.execute(select(UserModel).where(UserModel.username == username))
        return res.scalar_one_or_none()

    async def get_by_id(self, user_id: str) -> Optional[UserModel]:
        res = await self._db.execute(select(UserModel).where(UserModel.id == user_id))
        return res.scalar_one_or_none()

    async def create(
        self,
        username: str,
        hashed_password: str,
        full_name: str = "",
        role: str = "researcher",
    ) -> UserModel:
        user = UserModel(
            username=username,
            hashed_password=hashed_password,
            full_name=full_name,
            role=role,
            is_active=True,
        )
        self._db.add(user)
        await self._db.flush()
        return user

    async def set_active(self, username: str, is_active: bool) -> Optional[UserModel]:
        user = await self.get_by_username(username)
        if user is None:
            return None
        user.is_active = is_active
        await self._db.flush()
        return user

    async def list_all(self) -> list[UserModel]:
        res = await self._db.execute(select(UserModel).order_by(UserModel.created_at.asc()))
        return list(res.scalars().all())


class SessionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._db = session

    async def create(
        self,
        session_id: str,
        owner_user_id: str,
        patient_reference: str,
        organ: str = "liver",
        patient_profile: Optional[dict[str, Any]] = None,
        anatomy_snapshot: Optional[dict[str, Any]] = None,
    ) -> SimulationSessionModel:
        obj = SimulationSessionModel(
            id=session_id,
            owner_user_id=owner_user_id,
            patient_reference=patient_reference,
            organ=organ,
            patient_profile=patient_profile or {},
            anatomy_snapshot=anatomy_snapshot or {},
            status="active",
        )
        self._db.add(obj)
        await self._db.flush()
        return obj

    async def get_owned(self, session_id: str, owner_user_id: str) -> Optional[SimulationSessionModel]:
        res = await self._db.execute(
            select(SimulationSessionModel).where(SimulationSessionModel.id == session_id)
        )
        obj = res.scalar_one_or_none()
        if obj is None or obj.status == "deleted":
            return None
        if obj.owner_user_id != owner_user_id:
            raise OwnershipError(
                f"User {owner_user_id} does not own session {session_id}"
            )
        return obj

    async def get_by_id_for_read(
        self, session_id: str, owner_user_id: str, allow_any: bool = False
    ) -> Optional[SimulationSessionModel]:
        res = await self._db.execute(
            select(SimulationSessionModel).where(SimulationSessionModel.id == session_id)
        )
        obj = res.scalar_one_or_none()
        if obj is None or obj.status == "deleted":
            return None
        if not allow_any and obj.owner_user_id != owner_user_id:
            raise OwnershipError(
                f"User {owner_user_id} does not own session {session_id}"
            )
        return obj

    async def list_for_owner(self, owner_user_id: str, allow_any: bool = False) -> list[SimulationSessionModel]:
        stmt = select(SimulationSessionModel).where(SimulationSessionModel.status != "deleted")
        if not allow_any:
            stmt = stmt.where(SimulationSessionModel.owner_user_id == owner_user_id)
        stmt = stmt.order_by(SimulationSessionModel.updated_at.desc())
        res = await self._db.execute(stmt)
        return list(res.scalars().all())

    async def get_action_high_water_marks(self) -> dict[str, int]:
        """Return max action_number per session_id for restart-persistent replay checks (P911-007)."""
        res = await self._db.execute(
            select(ProposedActionModel.session_id, func.max(ProposedActionModel.action_number))
            .group_by(ProposedActionModel.session_id)
        )
        return {str(sid): int(seq) for sid, seq in res.all() if seq is not None}

    async def list_actions_for_session(self, session_id: str) -> list[tuple[
        ProposedActionModel,
        Optional[AnalyticalAssessmentModel],
        Optional[QnxDecisionModel],
        Optional[FinalArbitrationResultModel],
    ]]:
        actions = (
            await self._db.execute(
                select(ProposedActionModel)
                .where(ProposedActionModel.session_id == session_id)
                .order_by(ProposedActionModel.action_number.asc())
            )
        ).scalars().all()
        out = []
        for act in actions:
            aa = (await self._db.execute(select(AnalyticalAssessmentModel).where(AnalyticalAssessmentModel.action_id == act.id))).scalar_one_or_none()
            qd = (await self._db.execute(select(QnxDecisionModel).where(QnxDecisionModel.action_id == act.id))).scalar_one_or_none()
            fa = (await self._db.execute(select(FinalArbitrationResultModel).where(FinalArbitrationResultModel.action_id == act.id))).scalar_one_or_none()
            out.append((act, aa, qd, fa))
        return out

    async def delete_owned(self, session_id: str, owner_user_id: str) -> bool:
        obj = await self.get_owned(session_id, owner_user_id)
        if obj is None:
            return False

        audit_count = (
            await self._db.execute(
                select(func.count()).select_from(AuditEventModel).where(
                    AuditEventModel.session_id == session_id
                )
            )
        ).scalar_one()

        if audit_count == 0:
            await self._db.delete(obj)
        else:
            # Preserve append-only audit trail while closing/deleting session visibility
            obj.status = "deleted"
            obj.closed_at = datetime.now(timezone.utc)
        await self._db.flush()
        return True

    async def record_action_outcome(
        self,
        *,
        session_obj: SimulationSessionModel,
        action_id: str,
        action_number: int,
        action_type: str,
        x: float,
        y: float,
        z: float,
        risk_score: float,
        risk_level: str,
        analytical_status: str,
        analytical_details: dict[str, Any],
        correlation_id: str,
        qnx_decision_status: str,
        policy_version: Optional[str],
        policy_sha256: Optional[str],
        reason_codes: list[str],
        rule_ids: list[str],
        processing_duration_ns: Optional[int],
        deadline_met: Optional[bool],
        supervisor_health: str,
        final_decision: str,
        can_proceed: bool,
        fail_closed_triggered: bool,
        arbitration_reason: str,
    ) -> ProposedActionModel:
        action = ProposedActionModel(
            id=action_id,
            session_id=session_obj.id,
            action_number=action_number,
            action_type=action_type,
            x=x,
            y=y,
            z=z,
        )
        self._db.add(action)
        await self._db.flush()

        self._db.add(
            AnalyticalAssessmentModel(
                action_id=action.id,
                risk_score=risk_score,
                risk_level=risk_level,
                compliance_status=analytical_status,
                details=analytical_details,
            )
        )
        self._db.add(
            QnxDecisionModel(
                action_id=action.id,
                correlation_id=correlation_id,
                decision_status=qnx_decision_status,
                policy_version=policy_version,
                policy_sha256=policy_sha256,
                reason_codes=reason_codes,
                rule_ids=rule_ids,
                processing_duration_ns=processing_duration_ns,
                deadline_met=deadline_met,
                supervisor_health=supervisor_health,
            )
        )
        self._db.add(
            FinalArbitrationResultModel(
                action_id=action.id,
                final_decision=final_decision,
                can_proceed=can_proceed,
                fail_closed_triggered=fail_closed_triggered,
                reason=arbitration_reason,
            )
        )
        session_obj.action_counter = action_number
        if risk_level in {"high", "critical"}:
            session_obj.high_risk_count += 1
        if not can_proceed or final_decision in {"BLOCKED", "FAIL_CLOSED"}:
            session_obj.compliance_violations += 1
        await self._db.flush()
        return action


class AuditRepository:
    """Strictly insert-only repository for append-only AuditEventModel records."""

    def __init__(self, session: AsyncSession) -> None:
        self._db = session

    async def append_event(
        self,
        *,
        session_id: str,
        sequence_number: int,
        event_type: str,
        correlation_id: str,
        event_timestamp: str,
        payload: dict[str, Any],
        action_id: Optional[str] = None,
        event_id: Optional[str] = None,
    ) -> AuditEventModel:
        evt = AuditEventModel(
            event_id=event_id or f"EVT-{uuid.uuid4().hex[:12].upper()}",
            session_id=session_id,
            action_id=action_id,
            sequence_number=sequence_number,
            event_type=event_type,
            correlation_id=correlation_id,
            event_timestamp=event_timestamp,
            payload=payload,
        )
        self._db.add(evt)
        try:
            await self._db.flush()
        except IntegrityError as exc:
            raise DuplicateEventError(
                f"Duplicate audit event (event_id={evt.event_id}, session={session_id}, seq={sequence_number})"
            ) from exc
        return evt

    async def list_for_session(
        self,
        session_id: str,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[int, list[AuditEventModel]]:
        total = (
            await self._db.execute(
                select(func.count()).select_from(AuditEventModel).where(
                    AuditEventModel.session_id == session_id
                )
            )
        ).scalar_one()
        rows = (
            await self._db.execute(
                select(AuditEventModel)
                .where(AuditEventModel.session_id == session_id)
                .order_by(AuditEventModel.sequence_number.asc())
                .offset(offset)
                .limit(limit)
            )
        ).scalars().all()
        return total, list(rows)

    async def reconstruct_by_correlation_id(
        self, correlation_id: str
    ) -> dict[str, Any]:
        """End-to-end reconstruction of an action lifecycle from persisted tables."""
        events = (
            await self._db.execute(
                select(AuditEventModel)
                .where(AuditEventModel.correlation_id == correlation_id)
                .order_by(AuditEventModel.sequence_number.asc())
            )
        ).scalars().all()
        qnx_dec = (
            await self._db.execute(
                select(QnxDecisionModel).where(QnxDecisionModel.correlation_id == correlation_id)
            )
        ).scalar_one_or_none()

        action_obj = None
        analytical_obj = None
        arb_obj = None
        session_obj = None

        action_id = qnx_dec.action_id if qnx_dec is not None else (events[0].action_id if events else None)
        if action_id is not None:
            action_obj = (await self._db.execute(select(ProposedActionModel).where(ProposedActionModel.id == action_id))).scalar_one_or_none()
            analytical_obj = (await self._db.execute(select(AnalyticalAssessmentModel).where(AnalyticalAssessmentModel.action_id == action_id))).scalar_one_or_none()
            arb_obj = (await self._db.execute(select(FinalArbitrationResultModel).where(FinalArbitrationResultModel.action_id == action_id))).scalar_one_or_none()
            if action_obj is not None:
                session_obj = (await self._db.execute(select(SimulationSessionModel).where(SimulationSessionModel.id == action_obj.session_id))).scalar_one_or_none()

        sys_events = (
            await self._db.execute(
                select(SystemEventModel)
                .where(SystemEventModel.correlation_id == correlation_id)
                .order_by(SystemEventModel.created_at.asc())
            )
        ).scalars().all()

        missing_links: list[str] = []
        if action_obj is None:
            missing_links.append("proposed_action")
        if analytical_obj is None:
            missing_links.append("analytical_assessment")
        if qnx_dec is None:
            missing_links.append("qnx_decision")
        if arb_obj is None:
            missing_links.append("final_arbitration")
        if len(events) == 0:
            missing_links.append("audit_events")
        if len(sys_events) == 0:
            missing_links.append("system_events")

        return {
            "correlation_id": correlation_id,
            "session": {
                "session_id": session_obj.id,
                "owner_user_id": session_obj.owner_user_id,
                "organ": session_obj.organ,
                "status": session_obj.status,
            } if session_obj else None,
            "action": {
                "action_id": action_obj.id,
                "action_number": action_obj.action_number,
                "action_type": action_obj.action_type,
                "coordinates": {"x": action_obj.x, "y": action_obj.y, "z": action_obj.z},
                "proposed_at": action_obj.proposed_at.isoformat(),
            } if action_obj else None,
            "analytical_assessment": {
                "risk_score": analytical_obj.risk_score,
                "risk_level": analytical_obj.risk_level,
                "compliance_status": analytical_obj.compliance_status,
                "details": analytical_obj.details,
            } if analytical_obj else None,
            "qnx_decision": {
                "decision_status": qnx_dec.decision_status,
                "policy_version": qnx_dec.policy_version,
                "policy_sha256": qnx_dec.policy_sha256,
                "reason_codes": qnx_dec.reason_codes,
                "rule_ids": qnx_dec.rule_ids,
                "processing_duration_ns": qnx_dec.processing_duration_ns,
                "deadline_met": qnx_dec.deadline_met,
                "supervisor_health": qnx_dec.supervisor_health,
            } if qnx_dec else None,
            "final_arbitration": {
                "final_decision": arb_obj.final_decision,
                "can_proceed": arb_obj.can_proceed,
                "fail_closed_triggered": arb_obj.fail_closed_triggered,
                "reason": arb_obj.reason,
            } if arb_obj else None,
            "audit_events": [
                {
                    "event_id": e.event_id,
                    "sequence_number": e.sequence_number,
                    "event_type": e.event_type,
                    "event_timestamp": e.event_timestamp,
                    "payload": e.payload,
                }
                for e in events
            ],
            "system_events": [
                {
                    "id": se.id,
                    "source": se.source,
                    "severity": se.severity,
                    "event_type": se.event_type,
                    "details": se.details,
                    "created_at": se.created_at.isoformat(),
                }
                for se in sys_events
            ],
            "chain_complete": len(missing_links) == 0,
            "partial_trace": len(missing_links) > 0,
            "missing_links": missing_links,
        }


class SystemEventRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._db = session

    async def record(
        self,
        *,
        source: str,
        severity: str,
        event_type: str,
        correlation_id: str,
        actor_username: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
    ) -> SystemEventModel:
        evt = SystemEventModel(
            source=source,
            severity=severity,
            event_type=event_type,
            correlation_id=correlation_id,
            actor_username=actor_username,
            details=details or {},
        )
        self._db.add(evt)
        await self._db.flush()
        return evt

    async def list_events(
        self,
        *,
        source: Optional[str] = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[int, list[SystemEventModel]]:
        stmt = select(SystemEventModel)
        cnt_stmt = select(func.count()).select_from(SystemEventModel)
        if source:
            stmt = stmt.where(SystemEventModel.source == source)
            cnt_stmt = cnt_stmt.where(SystemEventModel.source == source)
        total = (await self._db.execute(cnt_stmt)).scalar_one()
        rows = (
            await self._db.execute(
                stmt.order_by(SystemEventModel.created_at.desc()).offset(offset).limit(limit)
            )
        ).scalars().all()
        return total, list(rows)
