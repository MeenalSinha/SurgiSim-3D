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
import threading
from abc import ABC, abstractmethod
from typing import Optional

from core.state import SimulationState


class SessionStore(ABC):
    @abstractmethod
    def get(self, session_id: str) -> Optional[SimulationState]:
        ...

    @abstractmethod
    def get_or_create(self, session_id: str) -> SimulationState:
        ...

    @abstractmethod
    def save(self, session_id: str, state: SimulationState) -> None:
        ...

    @abstractmethod
    def delete(self, session_id: str) -> None:
        ...


class InMemorySessionStore(SessionStore):
    """Thread-safe in-memory store. Suitable for single-worker deployment."""

    def __init__(self, max_sessions: int = 1000):
        self._store: dict[str, SimulationState] = {}
        self._lock = threading.Lock()
        self._max_sessions = max_sessions

    def get(self, session_id: str) -> Optional[SimulationState]:
        with self._lock:
            return self._store.get(session_id)

    def get_or_create(self, session_id: str) -> SimulationState:
        with self._lock:
            if session_id not in self._store:
                if len(self._store) >= self._max_sessions:
                    # Evict oldest entry (FIFO)
                    oldest = next(iter(self._store))
                    del self._store[oldest]
                self._store[session_id] = SimulationState()
            return self._store[session_id]

    def save(self, session_id: str, state: SimulationState) -> None:
        with self._lock:
            self._store[session_id] = state

    def delete(self, session_id: str) -> None:
        with self._lock:
            self._store.pop(session_id, None)

    def count(self) -> int:
        with self._lock:
            return len(self._store)


# --------------------------------------------------------------------------
# Production Redis implementation (uncomment when redis-py is installed)
# --------------------------------------------------------------------------
#
# import json, redis
#
# class RedisSessionStore(SessionStore):
#     def __init__(self, url: str = "redis://localhost:6379", ttl: int = 3600):
#         self._r = redis.from_url(url)
#         self._ttl = ttl
#
#     def _key(self, sid): return f"surgisim:session:{sid}"
#
#     def get(self, sid):
#         raw = self._r.get(self._key(sid))
#         if not raw: return None
#         state = SimulationState.__new__(SimulationState)
#         state.__dict__.update(json.loads(raw))
#         return state
#
#     def get_or_create(self, sid):
#         return self.get(sid) or SimulationState()
#
#     def save(self, sid, state):
#         self._r.setex(self._key(sid), self._ttl, json.dumps(state.__dict__))
#
#     def delete(self, sid):
#         self._r.delete(self._key(sid))
# --------------------------------------------------------------------------


# Singleton
_store_instance: Optional[SessionStore] = None


def get_session_store() -> SessionStore:
    global _store_instance
    if _store_instance is None:
        _store_instance = InMemorySessionStore()
    return _store_instance
