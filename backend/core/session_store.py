"""
Session Store — refactored to delegate to SQLAlchemy SessionService with ownership enforcement.
"""
from __future__ import annotations

import threading
from abc import ABC, abstractmethod
from typing import Optional

from core.state import SimulationState
from db.engine import get_db_manager
from services.session_service import SessionService


class SessionStore(ABC):
    @abstractmethod
    async def get(self, session_id: str, owner_username: str = "admin") -> Optional[SimulationState]:
        ...

    @abstractmethod
    async def get_or_create(self, session_id: str, owner_username: str = "admin") -> SimulationState:
        ...

    @abstractmethod
    async def save(self, session_id: str, state: SimulationState, owner_username: str = "admin") -> None:
        ...

    @abstractmethod
    async def delete(self, session_id: str, owner_username: str = "admin") -> bool:
        ...


class InMemorySessionStore(SessionStore):
    """Thread-safe in-memory store for isolated unit tests."""

    def __init__(self, max_sessions: int = 1000) -> None:
        self._store: dict[str, tuple[str, SimulationState]] = {}
        self._lock = threading.Lock()
        self._max_sessions = max_sessions

    async def get(self, session_id: str, owner_username: str = "admin") -> Optional[SimulationState]:
        with self._lock:
            item = self._store.get(session_id)
            if item is None:
                return None
            owner, state = item
            if owner != owner_username:
                raise PermissionError(f"User {owner_username} does not own session {session_id}")
            return state

    async def get_or_create(self, session_id: str, owner_username: str = "admin") -> SimulationState:
        with self._lock:
            if session_id not in self._store:
                if len(self._store) >= self._max_sessions:
                    oldest = next(iter(self._store))
                    del self._store[oldest]
                st = SimulationState()
                st.session_id = session_id
                self._store[session_id] = (owner_username, st)
            owner, state = self._store[session_id]
            if owner != owner_username:
                raise PermissionError(f"User {owner_username} does not own session {session_id}")
            return state

    async def save(self, session_id: str, state: SimulationState, owner_username: str = "admin") -> None:
        with self._lock:
            if session_id in self._store and self._store[session_id][0] != owner_username:
                raise PermissionError(f"User {owner_username} does not own session {session_id}")
            self._store[session_id] = (owner_username, state)

    async def delete(self, session_id: str, owner_username: str = "admin") -> bool:
        with self._lock:
            item = self._store.get(session_id)
            if item is None:
                return False
            if item[0] != owner_username:
                raise PermissionError(f"User {owner_username} does not own session {session_id}")
            del self._store[session_id]
            return True


class SQLAlchemySessionStore(SessionStore):
    """Normalized SQLAlchemy 2.x persistent session store with ownership enforcement."""

    async def get(self, session_id: str, owner_username: str = "admin") -> Optional[SimulationState]:
        mgr = get_db_manager()
        if mgr is None:
            return None
        async with mgr.session() as sess:
            svc = SessionService(sess)
            user = await svc.users.get_by_username(owner_username)
            if user is None:
                return None
            model = await svc.sessions.get_owned(session_id, user.id)
            if model is None:
                return None
            _, state = await svc.get_or_create_owned_state(
                session_id=session_id, owner_username=owner_username
            )
            return state

    async def get_or_create(self, session_id: str, owner_username: str = "admin") -> SimulationState:
        mgr = get_db_manager()
        if mgr is None:
            raise RuntimeError("DatabaseManager is not initialized")
        async with mgr.session() as sess:
            svc = SessionService(sess)
            _, state = await svc.get_or_create_owned_state(
                session_id=session_id, owner_username=owner_username
            )
            await sess.commit()
            return state

    async def save(self, session_id: str, state: SimulationState, owner_username: str = "admin") -> None:
        mgr = get_db_manager()
        if mgr is None:
            raise RuntimeError("DatabaseManager is not initialized")
        async with mgr.session() as sess:
            svc = SessionService(sess)
            model, _ = await svc.get_or_create_owned_state(
                session_id=session_id, owner_username=owner_username
            )
            await svc.sync_session_snapshot(model, state)
            await sess.commit()

    async def delete(self, session_id: str, owner_username: str = "admin") -> bool:
        mgr = get_db_manager()
        if mgr is None:
            raise RuntimeError("DatabaseManager is not initialized")
        async with mgr.session() as sess:
            svc = SessionService(sess)
            deleted = await svc.delete_session(session_id=session_id, owner_username=owner_username)
            await sess.commit()
            return deleted


_session_store: Optional[SessionStore] = None


def get_session_store() -> SessionStore:
    global _session_store
    if _session_store is None:
        _session_store = SQLAlchemySessionStore()
    return _session_store
