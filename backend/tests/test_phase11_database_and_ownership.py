"""Phase 11 Tests: SQLAlchemy 2.x, Alembic Migrations, SQLite WAL, Append-Only Audits, Ownership, Legacy Migration."""
from __future__ import annotations

import asyncio
import json
import sqlite3
from pathlib import Path
import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError

from alembic import command
from alembic.config import Config as AlembicConfig
from db.engine import DatabaseManager
from db.legacy_migration import migrate_legacy_sqlite
from db.repositories import AuditRepository, DuplicateEventError, OwnershipError, SessionRepository, UserRepository

_BACKEND_ROOT = Path(__file__).resolve().parent.parent


def _alembic_cfg(db_url: str) -> AlembicConfig:
    cfg = AlembicConfig(str(_BACKEND_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(_BACKEND_ROOT / "alembic"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    return cfg


class TestAlembicAndSqliteWal:
    def test_alembic_upgrade_downgrade_and_wal_pragmas(self, tmp_path):
        db_file = tmp_path / "test_mig.db"
        db_url = f"sqlite+aiosqlite:///{db_file.as_posix()}"
        cfg = _alembic_cfg(db_url)

        command.upgrade(cfg, "head")
        command.downgrade(cfg, "base")
        command.upgrade(cfg, "head")

        async def _check():
            mgr = DatabaseManager(db_url, sqlite_busy_timeout_ms=5000)
            try:
                pragmas = await mgr.verify_sqlite_pragmas()
                assert str(pragmas["journal_mode"]).lower() == "wal"
                assert pragmas["foreign_keys"] == 1
                assert pragmas["busy_timeout"] == 5000
            finally:
                await mgr.dispose()

        asyncio.run(_check())

    def test_postgresql_engine_configuration_validated(self):
        mgr = DatabaseManager("postgresql+asyncpg://user:pass@localhost:5432/surgisim_rt")
        assert mgr.is_postgresql is True
        assert mgr.is_sqlite is False
        asyncio.run(mgr.dispose())


class TestAppendOnlyAndOwnership:
    @pytest.mark.asyncio
    async def test_append_only_triggers_and_ownership_and_concurrency(self, tmp_path):
        db_file = tmp_path / "test_phase11.db"
        db_url = f"sqlite+aiosqlite:///{db_file.as_posix()}"
        mgr = DatabaseManager(db_url, sqlite_busy_timeout_ms=5000)
        from core.database import run_alembic_upgrade_async
        await run_alembic_upgrade_async(mgr)
        try:
            async with mgr.session() as sess:
                u_repo = UserRepository(sess)
                alice = await u_repo.create("alice", "hash_a", "Alice")
                bob = await u_repo.create("bob", "hash_b", "Bob")
                alice_id, bob_id = alice.id, bob.id

                s_repo = SessionRepository(sess)
                sess_a = await s_repo.create("SESS-A", alice_id, "P-A")
                sess_empty = await s_repo.create("SESS-EMPTY", alice_id, "P-EMPTY")

                a_repo = AuditRepository(sess)
                await a_repo.append_event(
                    event_id="EVT-1",
                    session_id=sess_a.id,
                    sequence_number=1,
                    event_type="ACTION_EVALUATED",
                    correlation_id="CORR-1",
                    event_timestamp="2026-12-10T10:00:00Z",
                    payload={"decision": "BLOCKED"},
                )
                await sess.commit()

                # Duplicate event rejected
                with pytest.raises(DuplicateEventError):
                    await a_repo.append_event(
                        event_id="EVT-1",
                        session_id=sess_a.id,
                        sequence_number=2,
                        event_type="ACTION_EVALUATED",
                        correlation_id="CORR-2",
                        event_timestamp="2026-12-10T10:00:01Z",
                        payload={},
                    )
                await sess.rollback()

            # Cross-user ownership rejected
            async with mgr.session() as sess:
                s_repo = SessionRepository(sess)
                with pytest.raises(OwnershipError):
                    await s_repo.get_owned("SESS-A", bob_id)
                with pytest.raises(OwnershipError):
                    await s_repo.delete_owned("SESS-A", bob_id)

                # Owner can delete empty session (hard delete) & audited session (soft delete)
                assert await s_repo.delete_owned("SESS-EMPTY", alice_id) is True
                assert await s_repo.get_owned("SESS-EMPTY", alice_id) is None
                assert await s_repo.delete_owned("SESS-A", alice_id) is True
                assert await s_repo.get_owned("SESS-A", alice_id) is None
                await sess.commit()

            # Database triggers reject UPDATE and DELETE on audit_events
            async with mgr.session() as sess:
                with pytest.raises((IntegrityError, OperationalError)):
                    await sess.execute(text("UPDATE audit_events SET event_type = 'TAMPERED' WHERE event_id = 'EVT-1'"))
                await sess.rollback()
                with pytest.raises((IntegrityError, OperationalError)):
                    await sess.execute(text("DELETE FROM audit_events WHERE event_id = 'EVT-1'"))
                await sess.rollback()

            # Concurrent writers under WAL
            async def _append_seq(seq_num: int):
                async with mgr.session() as s:
                    repo = AuditRepository(s)
                    await repo.append_event(
                        event_id=f"EVT-CONC-{seq_num}",
                        session_id="SESS-A",
                        sequence_number=seq_num,
                        event_type="CONCURRENT_EVT",
                        correlation_id=f"C-{seq_num}",
                        event_timestamp="2026-12-10T10:01:00Z",
                        payload={"n": seq_num},
                    )
                    await s.commit()

            await asyncio.gather(*[_append_seq(i) for i in range(10, 18)])
            async with mgr.session() as sess:
                total, _ = await AuditRepository(sess).list_for_session("SESS-A")
                assert total == 9
        finally:
            await mgr.dispose()


class TestLegacyMigration:
    @pytest.mark.asyncio
    async def test_legacy_sqlite_migration_with_quarantine(self, tmp_path):
        legacy_db = tmp_path / "legacy.db"
        conn = sqlite3.connect(str(legacy_db))
        conn.execute("CREATE TABLE users (username TEXT PRIMARY KEY, hashed_password TEXT, full_name TEXT, created_at TEXT)")
        conn.execute("CREATE TABLE sessions (session_id TEXT PRIMARY KEY, data TEXT, updated_at TEXT)")
        conn.execute("CREATE TABLE audit_entries (entry_id TEXT PRIMARY KEY, session_id TEXT, timestamp TEXT, action_number INTEGER, data TEXT)")
        conn.execute("INSERT INTO users VALUES ('admin', 'hash1', 'Admin', '2026-01-01')")
        conn.execute(
            "INSERT INTO sessions VALUES ('S-GOOD', ?, '2026-01-01')",
            (json.dumps({"patient_data": {"patient_id": "P-1", "organ": "liver"}, "action_counter": 1}),),
        )
        conn.execute("INSERT INTO sessions VALUES ('S-CORRUPT', '{bad-json', '2026-01-01')")
        conn.execute(
            "INSERT INTO audit_entries VALUES ('AUD-1', 'S-GOOD', '2026-01-01T00:00:00Z', 1, ?)",
            (json.dumps({"compliance_decision": "APPROVED"}),),
        )
        conn.execute(
            "INSERT INTO audit_entries VALUES ('AUD-ORPHAN', 'S-MISSING', '2026-01-01T00:00:00Z', 1, ?)",
            (json.dumps({"compliance_decision": "BLOCKED"}),),
        )
        conn.commit()
        conn.close()

        target_db = tmp_path / "target.db"
        db_url = f"sqlite+aiosqlite:///{target_db.as_posix()}"
        mgr = DatabaseManager(db_url)
        from core.database import run_alembic_upgrade_async
        await run_alembic_upgrade_async(mgr)
        try:
            async with mgr.session() as sess:
                summary = await migrate_legacy_sqlite(legacy_db, sess, default_owner_username="admin")
                await sess.commit()
                assert summary.users_migrated == 1
                assert summary.sessions_migrated == 1
                assert summary.audit_events_migrated == 1
                assert summary.quarantined_records == 2
        finally:
            await mgr.dispose()


def test_alembic_upgrade_in_production_without_app_secrets(tmp_path, monkeypatch):
    """FINAL-P18-001 regression: alembic upgrade head must work in APP_ENV=production without JWT/QNX secrets."""
    import os
    import subprocess
    import sys

    db_file = tmp_path / "prod_mig_only.db"
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in {"JWT_SECRET", "QNX_IPC_HMAC_KEY", "QNX_EXPECTED_POLICY_SHA256", "BOOTSTRAP_ADMIN_PASSWORD"}
    }
    env["APP_ENV"] = "production"
    env["DATABASE_URL"] = f"sqlite+aiosqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parent.parent
    proc = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=str(backend_dir),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"alembic upgrade failed: {proc.stderr}\n{proc.stdout}"
    assert db_file.exists()


def test_postgres_url_reserved_password_characters_percent_encoded():
    """Verify POSTGRES_PASSWORD containing reserved URI characters is safely percent-encoded."""
    from db.url_config import resolve_database_url
    from core.config import Settings

    env = {
        "APP_ENV": "production",
        "POSTGRES_HOST": "postgres",
        "POSTGRES_PORT": "5432",
        "POSTGRES_DB": "surgisim_rt",
        "POSTGRES_USER": "surgi@user",
        "POSTGRES_PASSWORD": "p@ss:w/ord%#1",
    }
    url = resolve_database_url(env=env)
    assert url == "postgresql+asyncpg://surgi%40user:p%40ss%3Aw%2Ford%25%231@postgres:5432/surgisim_rt"

    s = Settings(
        _env_file=None,
        app_env="production",
        postgres_host="postgres",
        postgres_port=5432,
        postgres_db="surgisim_rt",
        postgres_user="surgi@user",
        postgres_password="p@ss:w/ord%#1",
        jwt_secret="j" * 32,
        qnx_ipc_hmac_key="h" * 32,
        qnx_expected_policy_sha256="a" * 64,
    )
    assert s.database_url == url
