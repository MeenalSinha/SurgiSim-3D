"""
Phase 17 Host Benchmark: End-to-End FastAPI /v1/simulate + 7-Agent + Bridge + SQLite Persistence.
Uses tracemalloc and time.perf_counter_ns() against an isolated disposable SQLite DB.
"""
from __future__ import annotations

import asyncio
import importlib
import os
from pathlib import Path
import sys
import tempfile
import time
import tracemalloc

_REPO_ROOT = Path(__file__).resolve().parents[2]
_BACKEND_DIR = _REPO_ROOT / "backend"
for p in (str(_REPO_ROOT), str(_BACKEND_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from httpx import ASGITransport, AsyncClient
from benchmarks.common.benchmark_config import BenchmarkConfig
from benchmarks.common.environment_info import collect_environment_info
from benchmarks.common.result_writer import write_benchmark_results
from benchmarks.common.statistics import summarize_ns
from core.config import reset_settings_cache
from tests.integration.conftest import QnxTestDoubleServer, TEST_POLICY_SHA


async def run_end_to_end_benchmark(cfg: BenchmarkConfig) -> dict[str, object]:
    tmp_dir = Path(tempfile.mkdtemp(prefix="surgisim_bench_"))
    db_file = tmp_dir / "bench_e2e.db"
    srv = QnxTestDoubleServer(hmac_key=cfg.hmac_key)
    port = await srv.start()

    os.environ["APP_ENV"] = "test"
    os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{db_file.as_posix()}"
    os.environ["BOOTSTRAP_ADMIN_PASSWORD"] = "BenchAdminPass!2026"
    os.environ["RATE_LIMIT_SIMULATE_PER_MIN"] = "5000"
    os.environ["QNX_BRIDGE_ENABLED"] = "true"
    os.environ["QNX_GATEWAY_HOST"] = "127.0.0.1"
    os.environ["QNX_GATEWAY_PORT"] = str(port)
    os.environ["QNX_IPC_HMAC_KEY"] = cfg.hmac_key.decode("ascii")
    os.environ["QNX_EXPECTED_POLICY_SHA256"] = TEST_POLICY_SHA
    reset_settings_cache()

    import main as main_mod
    importlib.reload(main_mod)

    samples_ns: list[int] = []
    errors = 0
    tracemalloc.start()
    try:
        async with main_mod.lifespan(main_mod.app):
            transport = ASGITransport(app=main_mod.app)
            async with AsyncClient(transport=transport, base_url="http://bench") as client:
                tok = (
                    await client.post("/v1/token", data={"username": "admin", "password": "BenchAdminPass!2026"})
                ).json()["access_token"]
                hdr = {"Authorization": f"Bearer {tok}"}

                total = cfg.warmup_iterations + cfg.measured_iterations
                for i in range(1, total + 1):
                    t0 = time.perf_counter_ns()
                    r = await client.post("/v1/simulate", json={"x": -5.0, "y": -5.0, "z": -5.0}, headers=hdr)
                    dt = time.perf_counter_ns() - t0
                    if i > cfg.warmup_iterations:
                        if r.status_code == 200:
                            samples_ns.append(dt)
                        else:
                            errors += 1

        cur_mem, peak_mem = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        total_s = sum(samples_ns) / 1_000_000_000.0 if samples_ns else 0.0
        stats = summarize_ns(samples_ns, error_count=errors)
        stats["throughput_rps"] = round(len(samples_ns) / total_s, 2) if total_s > 0 else 0.0
        stats["python_heap_current_mb"] = round(cur_mem / (1024 * 1024), 3)
        stats["python_heap_peak_mb"] = round(peak_mem / (1024 * 1024), 3)

        payload = {
            "benchmark": "host_end_to_end_simulate_api",
            "target_note": "Host Python FastAPI + SQLite + QNX_TEST_DOUBLE",
            "environment": collect_environment_info(),
            "config": {"warmup": cfg.warmup_iterations, "samples": cfg.measured_iterations},
            "metrics": stats,
        }
        write_benchmark_results(tier="host", name="end_to_end_api", payload=payload, raw_samples_ns=samples_ns)
        return payload
    finally:
        await srv.stop()


if __name__ == "__main__":
    res = asyncio.run(run_end_to_end_benchmark(BenchmarkConfig()))
    print(res["metrics"])
