"""Replay protection, sequence validation, and QNX bridge health tracking."""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from typing import Optional

from qnx_bridge.exceptions import QnxReplayError


class ReplayProtectionCache:
    """Bounded cache rejecting duplicate request_ids and non-monotonic session sequences."""

    def __init__(self, max_capacity: int = 4096) -> None:
        if max_capacity < 1:
            raise ValueError("max_capacity must be >= 1")
        self._max_capacity = max_capacity
        self._seen_request_ids: OrderedDict[str, int] = OrderedDict()
        self._last_seq_by_session: dict[str, int] = {}

    def seed_session_sequence(self, session_id: str, high_water_seq: int) -> None:
        """Restore persistent sequence high-water mark after process restart (P911-007)."""
        if session_id and high_water_seq > self._last_seq_by_session.get(session_id, 0):
            self._last_seq_by_session[session_id] = int(high_water_seq)

    def register_outbound(self, request_id: str, session_id: str, sequence_num: int) -> None:
        if not request_id or not session_id or sequence_num < 1:
            raise QnxReplayError("Invalid request_id, session_id, or sequence_num")

        if request_id in self._seen_request_ids:
            raise QnxReplayError(f"Duplicate/replayed request_id: {request_id}")

        last_seq = self._last_seq_by_session.get(session_id, 0)
        if sequence_num <= last_seq:
            raise QnxReplayError(
                f"Non-monotonic sequence_num {sequence_num} <= {last_seq} for session {session_id}"
            )

        self._seen_request_ids[request_id] = sequence_num
        self._seen_request_ids.move_to_end(request_id)
        while len(self._seen_request_ids) > self._max_capacity:
            self._seen_request_ids.popitem(last=False)

        self._last_seq_by_session[session_id] = sequence_num

    def verify_inbound(
        self,
        expected_request_id: str,
        expected_sequence_num: int,
        actual_request_id: str,
        actual_sequence_num: int,
    ) -> None:
        if actual_request_id != expected_request_id:
            raise QnxReplayError(
                f"Stale or mismatched response request_id: expected {expected_request_id}, got {actual_request_id}"
            )
        if actual_sequence_num != expected_sequence_num:
            raise QnxReplayError(
                f"Mismatched response sequence_num: expected {expected_sequence_num}, got {actual_sequence_num}"
            )


@dataclass
class BridgeHealthStatus:
    connected: bool = False
    last_error: Optional[str] = None
    last_reason_code: Optional[str] = None
    supervisor_health: str = "UNKNOWN"
    policy_version: Optional[str] = None
    policy_sha256: Optional[str] = None
    last_checked_utc: Optional[str] = None
    total_requests: int = 0
    total_failures: int = 0
