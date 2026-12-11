"""Structured fault-injection evidence collector writing JSON reports under tests/fault_injection/reports/."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import time


@dataclass
class FaultEvidenceRecord:
    scenario_id: str
    fault_injected_utc: str
    detection_duration_ms: float
    immediate_outcome: str
    recovery_outcome: str
    status: str
    notes: str = ""


class EvidenceCollector:
    def __init__(self, report_dir: Path | None = None) -> None:
        self.report_dir = report_dir or Path(__file__).resolve().parents[1] / "reports"
        self.report_dir.mkdir(parents=True, exist_ok=True)
        self.records: list[FaultEvidenceRecord] = []

    def record(
        self,
        *,
        scenario_id: str,
        start_ns: int,
        immediate_outcome: str,
        recovery_outcome: str,
        status: str,
        notes: str = "",
    ) -> FaultEvidenceRecord:
        rec = FaultEvidenceRecord(
            scenario_id=scenario_id,
            fault_injected_utc=datetime.now(timezone.utc).isoformat(),
            detection_duration_ms=round((time.perf_counter_ns() - start_ns) / 1_000_000.0, 3),
            immediate_outcome=immediate_outcome,
            recovery_outcome=recovery_outcome,
            status=status,
            notes=notes,
        )
        self.records.append(rec)
        return rec

    def write_report(self, filename: str = "fault_injection_summary.json") -> Path:
        out = self.report_dir / filename
        out.write_text(json.dumps([asdict(r) for r in self.records], indent=2), encoding="utf-8")
        return out
