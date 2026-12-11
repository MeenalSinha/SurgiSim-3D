"""Scenario 7: Duplicate or Replayed Message — duplicate request_id & non-monotonic sequence."""
from __future__ import annotations

import pytest
from qnx_bridge.exceptions import QnxReplayError
from qnx_bridge.health import ReplayProtectionCache


def test_replay_duplicate_request_id_and_stale_sequence_rejected():
    cache = ReplayProtectionCache(max_capacity=64)
    cache.register_outbound("REQ-1", "S-1", 1)
    cache.register_outbound("REQ-2", "S-1", 2)

    with pytest.raises(QnxReplayError):
        cache.register_outbound("REQ-1", "S-1", 3)
    with pytest.raises(QnxReplayError):
        cache.register_outbound("REQ-3", "S-1", 2)
    with pytest.raises(QnxReplayError):
        cache.register_outbound("REQ-4", "S-1", 1)

    # Cross-session sequence isolation preserved
    cache.register_outbound("REQ-5", "S-2", 1)
