"""
Phase 17 Host Benchmark: TCP + SRT1 + HMAC-SHA256 Bridge Roundtrip (QNX_TEST_DOUBLE).
Explicitly labeled as host preliminary benchmark — never presented as native QNX hardware performance.
"""
from __future__ import annotations

import asyncio
from pathlib import Path
import sys
import time

_REPO_ROOT = Path(__file__).resolve().parents[2]
_BACKEND_DIR = _REPO_ROOT / "backend"
for p in (str(_REPO_ROOT), str(_BACKEND_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from benchmarks.common.benchmark_config import BenchmarkConfig
from benchmarks.common.environment_info import collect_environment_info
from benchmarks.common.result_writer import write_benchmark_results
from benchmarks.common.statistics import summarize_ns
from qnx_bridge.client import QnxBridgeClient
from qnx_bridge.models import ActionProposal, Position3D
from tests.integration.conftest import QnxTestDoubleServer, TEST_POLICY_SHA


async def run_bridge_benchmark(cfg: BenchmarkConfig) -> dict[str, object]:
    srv = QnxTestDoubleServer(hmac_key=cfg.hmac_key)
    port = await srv.start()
    client = QnxBridgeClient(
        host="127.0.0.1",
        port=port,
        hmac_key=cfg.hmac_key,
        replay_cache_capacity=max(4096, cfg.warmup_iterations + cfg.measured_iterations + 64),
        expected_policy_version="1.0.0",
        expected_policy_sha256=TEST_POLICY_SHA,
    )
    samples_ns: list[int] = []
    errors = 0
    try:
        for i in range(1, cfg.warmup_iterations + cfg.measured_iterations + 1):
            prop = ActionProposal(
                request_id=f"B-REQ-{i}",
                sequence_num=i,
                session_id="BENCH-BRIDGE",
                action_id=f"ACT-{i:04d}",
                organ="liver",
                action_type="incision",
                position=Position3D(x=-5.0, y=-5.0, z=-5.0),
                patient_baseline_risk=0.1,
                request_timestamp_utc="2026-12-11T00:00:00Z",
            )
            t0 = time.perf_counter_ns()
            try:
                await client.send_action_proposal(prop)
                dt = time.perf_counter_ns() - t0
                if i > cfg.warmup_iterations:
                    samples_ns.append(dt)
            except Exception:
                if i > cfg.warmup_iterations:
                    errors += 1

        total_s = sum(samples_ns) / 1_000_000_000.0 if samples_ns else 0.0
        stats = summarize_ns(samples_ns, error_count=errors)
        stats["throughput_rps"] = round(len(samples_ns) / total_s, 2) if total_s > 0 else 0.0
        payload = {
            "benchmark": "host_tcp_srt1_hmac_bridge_roundtrip",
            "target_note": "Host Python QNX_TEST_DOUBLE — NOT native QNX gateway",
            "environment": collect_environment_info(),
            "config": {"warmup": cfg.warmup_iterations, "samples": cfg.measured_iterations},
            "metrics": stats,
        }
        write_benchmark_results(tier="host", name="bridge_roundtrip", payload=payload, raw_samples_ns=samples_ns)
        return payload
    finally:
        await client.close()
        await srv.stop()


if __name__ == "__main__":
    res = asyncio.run(run_bridge_benchmark(BenchmarkConfig()))
    print(res["metrics"])
