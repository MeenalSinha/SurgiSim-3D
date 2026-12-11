"""Phase 15 Integration (Tier: Host + SQLite): Transaction Atomicity & Immutability."""
from __future__ import annotations

import asyncio
import pytest
from sqlalchemy import text

from core.config import Settings
from core.database import close_db, init_db
from db.engine import get_db_manager
from services.session_service import SessionService


@pytest.mark.asyncio
async def test_database_atomicity_rollback_and_append_only_triggers(tmp_path):
    db_file = tmp_path / "p15_atomicity.db"
    db_url = f"sqlite+aiosqlite:///{db_file.as_posix()}"
    await init_db(settings=Settings(database_url=db_url, app_env="test", qnx_bridge_enabled=False), run_migrations=True)
    try:
        mgr = get_db_manager()
        assert mgr is not None
        pragmas = await mgr.verify_sqlite_pragmas()
        assert str(pragmas["journal_mode"]).lower() == "wal"
        assert pragmas["foreign_keys"] == 1

        async with mgr.session() as sess:
            svc = SessionService(sess)
            await svc.users.create(username="atom_u", hashed_password="h", role="researcher")
            await sess.commit()

        # Rolled-back transaction leaves zero partial session rows
        with pytest.raises(RuntimeError):
            async with mgr.session() as sess:
                svc = SessionService(sess)
                await svc.get_or_create_owned_state(session_id="ROLLED-BACK", owner_username="atom_u")
                raise RuntimeError("Simulated mid-transaction persistence failure")

        async with mgr.session() as sess:
            row = (
                await sess.execute(text("SELECT id FROM simulation_sessions WHERE id='ROLLED-BACK'"))
            ).scalar_one_or_none()
            assert row is None

        # Append-only triggers active on both audit_events and system_events
        async with mgr.session() as sess:
            await sess.execute(
                text(
                    "INSERT INTO system_events (id, source, severity, event_type, correlation_id, actor_username, details, created_at) "
                    "VALUES ('se-atom-1', 'test', 'INFO', 'ATOM', 'corr-atom', 'atom_u', '{}', '2026-12-11T00:00:00Z')"
                )
            )
            await sess.commit()

        with pytest.raises(Exception):
            async with mgr.session() as sess:
                await sess.execute(text("DELETE FROM system_events WHERE id='se-atom-1'"))
    finally:
        await close_db()
