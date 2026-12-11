"""Async SQLAlchemy engine, SQLite WAL pragmas, and PostgreSQL support."""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncIterator, Optional
import weakref

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)


class DatabaseManager:
    """Manages SQLAlchemy AsyncEngine and AsyncSession lifecycle."""

    def __init__(self, database_url: str, sqlite_busy_timeout_ms: int = 5000) -> None:
        self.database_url = database_url
        self.sqlite_busy_timeout_ms = sqlite_busy_timeout_ms
        self.is_sqlite = database_url.startswith("sqlite+aiosqlite://")
        self.is_postgresql = database_url.startswith("postgresql+asyncpg://")

        engine_kwargs: dict = {"echo": False, "future": True}
        if self.is_postgresql:
            engine_kwargs["pool_pre_ping"] = True
            engine_kwargs["pool_size"] = 10
            engine_kwargs["max_overflow"] = 20

        self.engine: AsyncEngine = create_async_engine(database_url, **engine_kwargs)

        if self.is_sqlite:
            timeout_ms = int(self.sqlite_busy_timeout_ms)

            @event.listens_for(self.engine.sync_engine, "connect")
            def _set_sqlite_pragmas(dbapi_conn, _connection_record):
                cursor = dbapi_conn.cursor()
                cursor.execute("PRAGMA journal_mode=WAL;")
                cursor.execute("PRAGMA foreign_keys=ON;")
                cursor.execute(f"PRAGMA busy_timeout={timeout_ms};")
                cursor.close()

        self.session_factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
            bind=self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )
        self._sqlite_locks: weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Lock] = weakref.WeakKeyDictionary()

    def _get_sqlite_lock(self) -> Optional[asyncio.Lock]:
        if not self.is_sqlite:
            return None
        loop = asyncio.get_running_loop()
        lock = self._sqlite_locks.get(loop)
        if lock is None:
            lock = asyncio.Lock()
            self._sqlite_locks[loop] = lock
        return lock

    @asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
        lock = self._get_sqlite_lock()
        if lock is not None:
            async with lock:
                async with self.session_factory() as sess:
                    try:
                        yield sess
                    except Exception:
                        await sess.rollback()
                        raise
        else:
            async with self.session_factory() as sess:
                try:
                    yield sess
                except Exception:
                    await sess.rollback()
                    raise

    async def verify_sqlite_pragmas(self) -> dict[str, object]:
        """Query runtime PRAGMA settings to verify WAL, FK, and busy_timeout."""
        if not self.is_sqlite:
            return {"dialect": "postgresql"}
        async with self.engine.connect() as conn:
            jm = (await conn.execute(text("PRAGMA journal_mode;"))).scalar_one()
            fk = (await conn.execute(text("PRAGMA foreign_keys;"))).scalar_one()
            bt = (await conn.execute(text("PRAGMA busy_timeout;"))).scalar_one()
            return {"journal_mode": jm, "foreign_keys": fk, "busy_timeout": bt}

    async def health_check(self) -> bool:
        try:
            async with self.engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            return True
        except Exception:
            return False

    async def dispose(self) -> None:
        await self.engine.dispose()


_global_db_manager: Optional[DatabaseManager] = None


def init_db_manager(database_url: str, sqlite_busy_timeout_ms: int = 5000) -> DatabaseManager:
    global _global_db_manager
    _global_db_manager = DatabaseManager(database_url, sqlite_busy_timeout_ms)
    return _global_db_manager


def get_db_manager() -> Optional[DatabaseManager]:
    return _global_db_manager


def clear_db_manager() -> None:
    global _global_db_manager
    _global_db_manager = None
