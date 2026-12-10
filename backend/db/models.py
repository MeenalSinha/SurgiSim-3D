"""Normalized SQLAlchemy 2.x ORM models for SurgiSim-RT."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional
import uuid

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_str() -> str:
    return str(uuid.uuid4())


class UserModel(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(128), nullable=False, default="")
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="researcher")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now, onupdate=_utc_now)

    sessions: Mapped[list["SimulationSessionModel"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )


class ConfigurationVersionModel(Base):
    __tablename__ = "configuration_versions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    policy_version: Mapped[str] = mapped_column(String(32), nullable=False)
    policy_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    risk_model_version: Mapped[str] = mapped_column(String(32), nullable=False, default="1.2.0-math")
    activated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class SimulationSessionModel(Base):
    __tablename__ = "simulation_sessions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    owner_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    patient_reference: Mapped[str] = mapped_column(String(64), nullable=False)
    organ: Mapped[str] = mapped_column(String(32), nullable=False, default="liver")
    patient_profile: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    anatomy_snapshot: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="active")
    action_counter: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    high_risk_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    compliance_violations: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    config_version_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("configuration_versions.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now, onupdate=_utc_now)
    closed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    owner: Mapped["UserModel"] = relationship(back_populates="sessions")
    actions: Mapped[list["ProposedActionModel"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )
    audit_events: Mapped[list["AuditEventModel"]] = relationship(
        back_populates="session", passive_deletes=True
    )


class ProposedActionModel(Base):
    __tablename__ = "proposed_actions"
    __table_args__ = (
        UniqueConstraint("session_id", "action_number", name="uq_session_action_number"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid_str)
    session_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("simulation_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    action_number: Mapped[int] = mapped_column(Integer, nullable=False)
    action_type: Mapped[str] = mapped_column(String(32), nullable=False)
    x: Mapped[float] = mapped_column(Float, nullable=False)
    y: Mapped[float] = mapped_column(Float, nullable=False)
    z: Mapped[float] = mapped_column(Float, nullable=False)
    proposed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)

    session: Mapped["SimulationSessionModel"] = relationship(back_populates="actions")


class AnalyticalAssessmentModel(Base):
    __tablename__ = "analytical_assessments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    action_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("proposed_actions.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(24), nullable=False)
    compliance_status: Mapped[str] = mapped_column(String(24), nullable=False)
    details: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class QnxDecisionModel(Base):
    __tablename__ = "qnx_decisions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    action_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("proposed_actions.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    correlation_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    decision_status: Mapped[str] = mapped_column(String(24), nullable=False)
    policy_version: Mapped[str] = mapped_column(String(32), nullable=False, default="1.0.0")
    policy_sha256: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    reason_codes: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    rule_ids: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    processing_duration_ns: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    deadline_met: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    supervisor_health: Mapped[str] = mapped_column(String(32), nullable=False, default="UNKNOWN")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class FinalArbitrationResultModel(Base):
    __tablename__ = "final_arbitration_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    action_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("proposed_actions.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    final_decision: Mapped[str] = mapped_column(String(24), nullable=False)
    can_proceed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    fail_closed_triggered: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class AuditEventModel(Base):
    """Append-only audit events table protected by database triggers against UPDATE/DELETE."""
    __tablename__ = "audit_events"
    __table_args__ = (
        UniqueConstraint("session_id", "sequence_number", name="uq_audit_session_seq"),
        Index("ix_audit_correlation_id", "correlation_id"),
    )

    event_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid_str)
    session_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("simulation_sessions.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    action_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("proposed_actions.id", ondelete="RESTRICT"), nullable=True
    )
    sequence_number: Mapped[int] = mapped_column(Integer, nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    correlation_id: Mapped[str] = mapped_column(String(64), nullable=False)
    event_timestamp: Mapped[str] = mapped_column(String(64), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)

    session: Mapped["SimulationSessionModel"] = relationship(back_populates="audit_events")


class LegacyMigrationQuarantineModel(Base):
    """Preserves legacy records that could not be cleanly migrated without data loss."""
    __tablename__ = "legacy_migration_quarantine"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    source_table: Mapped[str] = mapped_column(String(64), nullable=False)
    source_key: Mapped[str] = mapped_column(String(128), nullable=False)
    raw_payload: Mapped[str] = mapped_column(Text, nullable=False)
    problem_description: Mapped[str] = mapped_column(Text, nullable=False)
    admin_action_required: Mapped[str] = mapped_column(Text, nullable=False)
    quarantined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class SystemEventModel(Base):
    """Operational and security telemetry events separate from clinical simulation audits."""
    __tablename__ = "system_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    source: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    correlation_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    actor_username: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    details: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)
