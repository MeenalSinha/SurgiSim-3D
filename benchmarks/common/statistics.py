"""Deterministic percentile, jitter, and summary statistics for Phase 17 benchmarks."""
from __future__ import annotations

import math
import statistics
from typing import Sequence


def percentile(sorted_vals: Sequence[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    k = (len(sorted_vals) - 1) * (pct / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return float(sorted_vals[int(k)])
    return float(sorted_vals[f] * (c - k) + sorted_vals[c] * (k - f))


def summarize_ns(samples_ns: Sequence[int], error_count: int = 0) -> dict[str, object]:
    vals_ms = sorted(s / 1_000_000.0 for s in samples_ns)
    n = len(vals_ms)
    if n == 0:
        return {"sample_count": 0, "error_count": error_count}
    mean_ms = statistics.fmean(vals_ms)
    stdev_ms = statistics.stdev(vals_ms) if n > 1 else 0.0
    return {
        "sample_count": n,
        "error_count": error_count,
        "min_ms": round(vals_ms[0], 4),
        "max_ms": round(vals_ms[-1], 4),
        "mean_ms": round(mean_ms, 4),
        "median_ms": round(percentile(vals_ms, 50.0), 4),
        "stdev_ms": round(stdev_ms, 4),
        "p50_ms": round(percentile(vals_ms, 50.0), 4),
        "p90_ms": round(percentile(vals_ms, 90.0), 4),
        "p95_ms": round(percentile(vals_ms, 95.0), 4),
        "p99_ms": round(percentile(vals_ms, 99.0), 4),
    }
