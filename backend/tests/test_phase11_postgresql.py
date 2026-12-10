"""Phase 11 Live PostgreSQL Integration Tests (executed against PostgreSQL 17 when SURGISIM_PG_TEST_URL is set)."""
from __future__ import annotations

import asyncio
import os
from pathlib import Path
import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError

from alembic import command
from alembic.config import Config as AlembicConfig
from core.database import run_alembic_upgrade_async
from db.engine import DatabaseManager
from db.repositories import AuditRepository, DuplicateEventError, OwnershipError, SessionRepository, UserRepository

_BACKEND_ROOT = Path(__file__).resolve().parent.parent
_PG_URL = os.environ.get("SURGISIM_PG_TEST_URL", "")

pytestmark = pytest.mark.skipif(
    not _PG_URL.startswith("postgresql+asyncpg://"),
    reason="SURGISIM_PG_TEST_URL not set; PostgreSQL runtime check skipped",
)


def _alembic_cfg(db_url: str) -> AlembicConfig:
    cfg = AlembicConfig(str(_BACKEND_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(_BACKEND_ROOT / "alembic"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    return cfg


@pytest.mark.asyncio
async def test_postgresql_migrations_triggers_ownership_and_concurrency():
    mgr = DatabaseManager(_PG_URL)
    try:
        # 1. Run Alembic migrations
        await run_alembic_upgrade_async(mgr)

        # 2. Users, Sessions, Ownership & Append-Only Audit Events
        async with mgr.session() as sess:
            u_repo = UserRepository(sess)
            alice = await u_repo.create("pg_alice", "hash_a", "Alice")
            bob = await u_repo.create("pg_bob", "hash_b", "Bob")
            alice_id, bob_id = alice.id, bob.id

            s_repo = SessionRepository(sess)
            sess_a = await s_repo.create("PG-SESS-1", alice_id, "PG-P1")

            a_repo = AuditRepository(sess)
            await a_repo.append_event(
                event_id="PG-EVT-1",
                session_id=sess_a.id,
                sequence_number=1,
                event_type="ACTION_EVALUATED",
                correlation_id="PG-CORR-1",
                event_timestamp="2026-12-10T12:00:00Z",
                payload={"decision": "ALLOW"},
            )
            await sess.commit()

        # 3. Duplicate event rejected
        async with mgr.session() as sess:
            a_repo = AuditRepository(sess)
            with pytest.raises(DuplicateEventError):
                await a_repo.append_event(
                    event_id="PG-EVT-1",
                    session_id="PG-SESS-1",
                    sequence_number=2,
                    event_type="DUP",
                    correlation_id="PG-CORR-2",
                    event_timestamp="2026-12-10T12:00:01Z",
                    payload={},
                )
            await sess.rollback()

        # 4. PostgreSQL trigger blocks UPDATE & DELETE on audit_events
        async with mgr.session() as sess:
            with pytest.raises((DBAPIError, IntegrityError)):
                await sess.execute(text("UPDATE audit_events SET event_type = 'TAMPER' WHERE event_id = 'PG-EVT-1'"))
            await sess.rollback()
            with pytest.raises((DBAPIError, IntegrityError)):
                await sess.execute(text("DELETE FROM audit_events WHERE event_id = 'PG-EVT-1'"))
            await sess.rollback()

        # 5. Cross-user ownership rejected
        async with mgr.session() as sess:
            with pytest.raises(OwnershipError):
                await SessionRepository(sess).get_owned("PG-SESS-1", bob_id)

        # 6. Concurrent asyncpg writes
        async def _write_evt(seq: int):
            async with mgr.session() as s:
                await AuditRepository(s).append_event(
                    event_id=f"PG-EVT-CONC-{seq}",
                    session_id="PG-SESS-1",
                    sequence_number=seq,
                    event_type="CONCURRENT_PG",
                    correlation_id=f"PG-C-{seq}",
                    event_timestamp="2026-12-10T12:01:00Z",
                    payload={"seq": seq},
                )
                await s.commit()

        await asyncio.gather(*[_write_evt(i) for i in range(10, 18)])
        async with mgr.session() as sess:
            total, _ = await AuditRepository(sess).list_for_session("PG-SESS-1")
            assert total == 9
    finally:
        await mgr.dispose()
