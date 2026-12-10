"""Database lifecycle & repository-backed helpers using SQLAlchemy 2.x AsyncEngine."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from alembic import command
from alembic.config import Config as AlembicConfig
from sqlalchemy import text

from core.config import Settings, get_settings
from db.engine import DatabaseManager, clear_db_manager, get_db_manager, init_db_manager
from db.repositories import UserRepository

_BACKEND_ROOT = Path(__file__).resolve().parent.parent


async def run_alembic_upgrade_async(mgr: DatabaseManager) -> None:
    """Apply Alembic migrations asynchronously using an active AsyncEngine."""
    cfg = AlembicConfig(str(_BACKEND_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(_BACKEND_ROOT / "alembic"))
    cfg.set_main_option("sqlalchemy.url", mgr.database_url)

    def _run_upgrade(sync_conn) -> None:
        cfg.attributes["connection"] = sync_conn
        command.upgrade(cfg, "head")

    async with mgr.engine.begin() as conn:
        await conn.run_sync(_run_upgrade)


async def init_db(settings: Optional[Settings] = None, run_migrations: bool = True) -> DatabaseManager:
    """Initialize global DatabaseManager and optionally apply Alembic migrations."""
    cfg = settings or get_settings()
    mgr = init_db_manager(cfg.database_url, cfg.sqlite_busy_timeout_ms)
    if run_migrations:
        await run_alembic_upgrade_async(mgr)
    if mgr.is_sqlite:
        await mgr.verify_sqlite_pragmas()
    return mgr


async def close_db() -> None:
    """Dispose global DatabaseManager engine on application shutdown."""
    mgr = get_db_manager()
    if mgr is not None:
        await mgr.dispose()
        clear_db_manager()


async def create_user(username: str, hashed_password: str, full_name: str = "", role: str = "researcher") -> None:
    mgr = get_db_manager()
    if mgr is None:
        raise RuntimeError("DatabaseManager is not initialized")
    async with mgr.session() as sess:
        repo = UserRepository(sess)
        existing = await repo.get_by_username(username)
        if existing is None:
            await repo.create(username=username, hashed_password=hashed_password, full_name=full_name, role=role)
        await sess.commit()


async def get_user(username: str) -> Optional[dict]:
    mgr = get_db_manager()
    if mgr is None:
        return None
    async with mgr.session() as sess:
        user = await UserRepository(sess).get_by_username(username)
        if user is None:
            return None
        return {
            "id": user.id,
            "username": user.username,
            "hashed_password": user.hashed_password,
            "full_name": user.full_name,
            "role": user.role,
            "is_active": user.is_active,
        }


async def check_db_health() -> bool:
    mgr = get_db_manager()
    if mgr is None:
        return False
    async with mgr.session() as sess:
        try:
            await sess.execute(text("SELECT 1"))
            return True
        except Exception:
            return False
