"""JSON and CSV benchmark artifact writer under benchmarks/results/ with historical archival."""
from __future__ import annotations

import csv
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Sequence


def write_benchmark_results(
    *,
    tier: str,
    name: str,
    payload: dict[str, Any],
    raw_samples_ns: Sequence[int],
) -> tuple[Path, Path]:
    out_dir = Path(__file__).resolve().parents[1] / "results" / tier
    history_dir = out_dir / "history"
    out_dir.mkdir(parents=True, exist_ok=True)
    history_dir.mkdir(parents=True, exist_ok=True)

    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    json_path = out_dir / f"{name}.json"
    csv_path = out_dir / f"{name}.csv"
    hist_json_path = history_dir / f"{name}_{ts}.json"
    hist_csv_path = history_dir / f"{name}_{ts}.csv"

    enriched = {"generated_at_utc": ts, **payload}
    serialized = json.dumps(enriched, indent=2)
    json_path.write_text(serialized, encoding="utf-8")
    hist_json_path.write_text(serialized, encoding="utf-8")

    for target_csv in (csv_path, hist_csv_path):
        with target_csv.open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["sample_index", "latency_ns", "latency_ms"])
            for idx, ns in enumerate(raw_samples_ns, start=1):
                w.writerow([idx, ns, round(ns / 1_000_000.0, 6)])

    return json_path, csv_path
