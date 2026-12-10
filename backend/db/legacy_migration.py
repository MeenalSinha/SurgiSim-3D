"""Safe legacy SQLite migration helper preserving un-migratable rows in quarantine."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import (
    AuditEventModel,
    LegacyMigrationQuarantineModel,
    SimulationSessionModel,
    UserModel,
)


@dataclass
class LegacyMigrationSummary:
    users_migrated: int = 0
    sessions_migrated: int = 0
    audit_events_migrated: int = 0
    quarantined_records: int = 0


async def migrate_legacy_sqlite(
    legacy_db_path: str | Path,
    target_session: AsyncSession,
    default_owner_username: Optional[str] = None,
) -> LegacyMigrationSummary:
    """
    Safely import users, sessions, and audit_entries from legacy SQLite into the normalized schema.
    Malformed JSON or unowned sessions without a verified owner are quarantined rather than discarded.
    """
    summary = LegacyMigrationSummary()
    path = Path(legacy_db_path)
    if not path.exists():
        return summary

    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    try:
        tables = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }

        # 1. Users
        if "users" in tables:
            for row in conn.execute("SELECT username, hashed_password, full_name FROM users"):
                uname = row["username"]
                existing = (
                    await target_session.execute(
                        select(UserModel).where(UserModel.username == uname)
                    )
                ).scalar_one_or_none()
                if existing is None:
                    target_session.add(
                        UserModel(
                            username=uname,
                            hashed_password=row["hashed_password"] or "",
                            full_name=row["full_name"] or "",
                            role="admin" if uname == "admin" else "researcher",
                        )
                    )
                    summary.users_migrated += 1
            await target_session.flush()

        default_owner_id: Optional[str] = None
        if default_owner_username:
            owner_row = (
                await target_session.execute(
                    select(UserModel).where(UserModel.username == default_owner_username)
                )
            ).scalar_one_or_none()
            if owner_row is not None:
                default_owner_id = owner_row.id

        # 2. Sessions
        migrated_session_ids: set[str] = set()
        if "sessions" in tables:
            for row in conn.execute("SELECT session_id, data FROM sessions"):
                sid = row["session_id"]
                raw_data = row["data"] or ""
                try:
                    parsed = json.loads(raw_data)
                    if not isinstance(parsed, dict):
                        raise ValueError("Session JSON is not an object")
                except Exception as exc:
                    target_session.add(
                        LegacyMigrationQuarantineModel(
                            source_table="sessions",
                            source_key=str(sid),
                            raw_payload=raw_data,
                            problem_description=f"Malformed legacy session JSON: {exc}",
                            admin_action_required="Inspect raw_payload and reconstruct or archive manually.",
                        )
                    )
                    summary.quarantined_records += 1
                    continue

                if default_owner_id is None:
                    target_session.add(
                        LegacyMigrationQuarantineModel(
                            source_table="sessions",
                            source_key=str(sid),
                            raw_payload=raw_data,
                            problem_description="Legacy session lacks owner_user_id and no default_owner_username was supplied.",
                            admin_action_required="Assign an explicit owner user before importing this session.",
                        )
                    )
                    summary.quarantined_records += 1
                    continue

                existing_s = (
                    await target_session.execute(
                        select(SimulationSessionModel).where(SimulationSessionModel.id == sid)
                    )
                ).scalar_one_or_none()
                if existing_s is None:
                    patient_data = parsed.get("patient_data") or {}
                    target_session.add(
                        SimulationSessionModel(
                            id=sid,
                            owner_user_id=default_owner_id,
                            patient_reference=str(patient_data.get("patient_id", sid)),
                            organ=str(patient_data.get("organ", "liver")),
                            patient_profile=patient_data,
                            anatomy_snapshot=parsed.get("anatomy_model") or {},
                            status="active",
                            action_counter=int(parsed.get("action_counter", 0)),
                            high_risk_count=int(parsed.get("high_risk_count", 0)),
                            compliance_violations=int(parsed.get("compliance_violations", 0)),
                        )
                    )
                    summary.sessions_migrated += 1
                migrated_session_ids.add(sid)
            await target_session.flush()

        # 3. Audit entries
        if "audit_entries" in tables:
            for idx, row in enumerate(
                conn.execute(
                    "SELECT entry_id, session_id, timestamp, action_number, data FROM audit_entries"
                ),
                start=1,
            ):
                eid = row["entry_id"]
                sid = row["session_id"]
                raw_data = row["data"] or ""
                try:
                    parsed = json.loads(raw_data)
                    if not isinstance(parsed, dict):
                        raise ValueError("Audit JSON is not an object")
                except Exception as exc:
                    target_session.add(
                        LegacyMigrationQuarantineModel(
                            source_table="audit_entries",
                            source_key=str(eid),
                            raw_payload=raw_data,
                            problem_description=f"Malformed legacy audit JSON: {exc}",
                            admin_action_required="Inspect raw_payload manually; do not discard original entry.",
                        )
                    )
                    summary.quarantined_records += 1
                    continue

                if sid not in migrated_session_ids:
                    target_session.add(
                        LegacyMigrationQuarantineModel(
                            source_table="audit_entries",
                            source_key=str(eid),
                            raw_payload=raw_data,
                            problem_description=f"Orphaned audit entry referencing un-migrated session '{sid}'.",
                            admin_action_required="Restore or assign parent session before re-importing.",
                        )
                    )
                    summary.quarantined_records += 1
                    continue

                existing_evt = (
                    await target_session.execute(
                        select(AuditEventModel).where(AuditEventModel.event_id == eid)
                    )
                ).scalar_one_or_none()
                if existing_evt is None:
                    seq = int(row["action_number"] or idx)
                    target_session.add(
                        AuditEventModel(
                            event_id=eid,
                            session_id=sid,
                            sequence_number=seq,
                            event_type="LEGACY_AUDIT_ENTRY",
                            correlation_id=str(parsed.get("correlation_id", eid)),
                            event_timestamp=str(row["timestamp"] or ""),
                            payload=parsed,
                        )
                    )
                    summary.audit_events_migrated += 1
            await target_session.flush()
    finally:
        conn.close()

    return summary
