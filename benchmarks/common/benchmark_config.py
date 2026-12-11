"""Configurable benchmark parameters (Phase 17) — zero hardcoded operational secrets."""
from __future__ import annotations

from dataclasses import dataclass
import os


@dataclass(frozen=True)
class BenchmarkConfig:
    warmup_iterations: int = int(os.environ.get("SURGISIM_BENCH_WARMUP", "10"))
    measured_iterations: int = int(os.environ.get("SURGISIM_BENCH_SAMPLES", "100"))
    concurrency: int = int(os.environ.get("SURGISIM_BENCH_CONCURRENCY", "4"))
    hmac_key: bytes = os.environ.get("SURGISIM_BENCH_HMAC_KEY", "benchmark-only-32-byte-hmac-key!").encode("ascii")
