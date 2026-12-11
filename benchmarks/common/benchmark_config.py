"""Configurable benchmark parameters (Phase 17) — zero hardcoded operational secrets."""
from __future__ import annotations

from dataclasses import dataclass, field
import os
import secrets


def _ephemeral_bench_hmac_key() -> bytes:
    """Return explicit env override or generate an ephemeral per-run 32-byte key for QNX_TEST_DOUBLE only."""
    env_val = os.environ.get("SURGISIM_BENCH_HMAC_KEY")
    if env_val:
        if len(env_val.encode("ascii")) < 32:
            raise ValueError("SURGISIM_BENCH_HMAC_KEY must be at least 32 bytes")
        return env_val.encode("ascii")
    # 16 random bytes -> 32 ASCII hex chars, strictly ephemeral and isolated from production
    return secrets.token_hex(16).encode("ascii")


@dataclass(frozen=True)
class BenchmarkConfig:
    warmup_iterations: int = int(os.environ.get("SURGISIM_BENCH_WARMUP", "10"))
    measured_iterations: int = int(os.environ.get("SURGISIM_BENCH_SAMPLES", "100"))
    concurrency: int = int(os.environ.get("SURGISIM_BENCH_CONCURRENCY", "4"))
    hmac_key: bytes = field(default_factory=_ephemeral_bench_hmac_key)
