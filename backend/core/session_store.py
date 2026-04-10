"""
Session Store — abstracts state persistence.

Current implementation: in-process dict (single worker).
Production swap: replace InMemorySessionStore with RedisSessionStore
without changing any caller code.

Usage:
    store = get_session_store()
    state = store.get_or_create(session_id)
    store.save(session_id, state)
"""
import sqlite3
import json
import threading
from abc import ABC, abstractmethod
from typing import Optional

from core.state import SimulationState
from core.database import load_session, save_session

class SessionStore(ABC):
    @abstractmethod
    async def get(self, session_id: str) -> Optional[SimulationState]:
        ...

    @abstractmethod
    async def get_or_create(self, session_id: str) -> SimulationState:
        ...

    @abstractmethod
    async def save(self, session_id: str, state: SimulationState) -> None:
        ...

    @abstractmethod
    async def delete(self, session_id: str) -> None:
        ...


class InMemorySessionStore(SessionStore):
    """Thread-safe in-memory store. Suitable for single-worker deployment."""

    def __init__(self, max_sessions: int = 1000):
        self._store: dict[str, SimulationState] = {}
        self._lock = threading.Lock()
        self._max_sessions = max_sessions

    async def get(self, session_id: str) -> Optional[SimulationState]:
        with self._lock:
            return self._store.get(session_id)

    async def get_or_create(self, session_id: str) -> SimulationState:
        with self._lock:
            if session_id not in self._store:
                if len(self._store) >= self._max_sessions:
                    # Evict oldest entry (FIFO)
                    oldest = next(iter(self._store))
                    del self._store[oldest]
                self._store[session_id] = SimulationState()
            return self._store[session_id]

    async def save(self, session_id: str, state: SimulationState) -> None:
        with self._lock:
            self._store[session_id] = state

    async def delete(self, session_id: str) -> None:
        with self._lock:
            self._store.pop(session_id, None)

    def count(self) -> int:
        with self._lock:
            return len(self._store)


class SQLiteSessionStore(SessionStore):
    """Persistent SQLite session store. Production ready for multi-worker."""

    async def get(self, session_id: str) -> Optional[SimulationState]:
        data = await load_session(session_id)
        if not data:
            return None
        state = SimulationState()
        # Handle simple dict update (SimulationState is a simple object)
        for key, value in data.items():
            setattr(state, key, value)
        return state

    async def get_or_create(self, session_id: str) -> SimulationState:
        state = await self.get(session_id)
        if not state:
            state = SimulationState()
            state.session_id = session_id
            await self.save(session_id, state)
        return state

    async def save(self, session_id: str, state: SimulationState) -> None:
        # Convert state to serializable dict
        data = {
            "session_id": state.session_id,
            "audit_log": state.audit_log,
            "actions": state.actions,
            "patient_data": state.patient_data,
            "anatomy_model": state.anatomy_model,
            "action_counter": state.action_counter,
            "high_risk_count": state.high_risk_count,
            "compliance_violations": state.compliance_violations,
        }
        await save_session(session_id, data)

    async def delete(self, session_id: str) -> None:
        # Not implemented in database.py yet, but optional for now
        pass


# Singleton
_store_instance: Optional[SessionStore] = None


def get_session_store() -> SessionStore:
    global _store_instance
    if _store_instance is None:
        # Default to SQLite for production readiness
        _store_instance = SQLiteSessionStore()
    return _store_instance
