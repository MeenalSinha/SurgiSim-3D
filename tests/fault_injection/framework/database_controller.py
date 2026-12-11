"""Disposable database controller for Phase 16 database outage/rollback fault tests."""
from __future__ import annotations

from pathlib import Path
from core.database import close_db, init_db
from db.engine import get_db_manager
from framework.fault_controller import assert_isolated_test_environment


class DisposableDatabaseController:
    def __init__(self, db_file: Path) -> None:
        assert_isolated_test_environment(db_path=db_file)
        self.db_file = db_file
        self.db_url = f"sqlite+aiosqlite:///{db_file.as_posix()}"

    async def start(self) -> None:
        await init_db(database_url=self.db_url, run_migrations=True)

    async def simulate_outage(self) -> None:
        await close_db()

    def is_available(self) -> bool:
        return get_db_manager() is not None
