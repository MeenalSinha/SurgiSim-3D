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
        policy_version: str,
        policy_sha256: str,
        reason_codes: list[str],
        rule_ids: list[str],
        processing_duration_ns: int,
        deadline_met: bool,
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
