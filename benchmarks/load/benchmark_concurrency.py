"""
Phase 17 Host Benchmark: Concurrent /v1/simulate Load & Throughput Profile (Profile B/C).
Measures concurrent session throughput, latency distribution, and error rate under load.
"""
from __future__ import annotations

import asyncio
import importlib
import os
from pathlib import Path
import sys
import tempfile
import time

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


async def run_concurrency_benchmark(cfg: BenchmarkConfig) -> dict[str, object]:
    tmp_dir = Path(tempfile.mkdtemp(prefix="surgisim_load_"))
    db_file = tmp_dir / "bench_load.db"
    srv = QnxTestDoubleServer(hmac_key=cfg.hmac_key)
    port = await srv.start()

    os.environ["APP_ENV"] = "test"
    os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{db_file.as_posix()}"
    os.environ["BOOTSTRAP_ADMIN_PASSWORD"] = "LoadAdminPass!2026"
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
    try:
        async with main_mod.lifespan(main_mod.app):
            transport = ASGITransport(app=main_mod.app)
            async with AsyncClient(transport=transport, base_url="http://bench") as client:
                tok = (
                    await client.post("/v1/token", data={"username": "admin", "password": "LoadAdminPass!2026"})
                ).json()["access_token"]
                hdr = {"Authorization": f"Bearer {tok}"}

                for w in range(cfg.concurrency):
                    r_cr = await client.post("/v1/sessions", json={"session_id": f"LOAD-S-{w}", "organ": "liver"}, headers=hdr)
                    assert r_cr.status_code == 200, f"create failed: {r_cr.status_code} {r_cr.text}"

                per_worker = max(5, cfg.measured_iterations // cfg.concurrency)

                async def _worker(wid: int) -> None:
                    nonlocal errors
                    sid = f"LOAD-S-{wid}"
                    for _ in range(per_worker):
                        t0 = time.perf_counter_ns()
                        r = await client.post("/v1/simulate", json={"x": -5.0, "y": -5.0, "z": -5.0, "patient_id": sid}, headers=hdr)
                        dt = time.perf_counter_ns() - t0
                        if r.status_code == 200:
                            samples_ns.append(dt)
                        else:
                            if errors == 0:
                                print(f"FIRST_LOAD_ERR worker={wid} status={r.status_code} body={r.text[:200]}")
                            errors += 1

                wall_t0 = time.perf_counter_ns()
                await asyncio.gather(*[_worker(w) for w in range(cfg.concurrency)])
                wall_s = (time.perf_counter_ns() - wall_t0) / 1_000_000_000.0

        stats = summarize_ns(samples_ns, error_count=errors)
        stats["concurrency"] = cfg.concurrency
        stats["wall_throughput_rps"] = round(len(samples_ns) / wall_s, 2) if wall_s > 0 else 0.0
        payload = {
            "benchmark": "host_concurrent_sessions_load",
            "target_note": "Host Python FastAPI + SQLite + QNX_TEST_DOUBLE",
            "environment": collect_environment_info(),
            "config": {"concurrency": cfg.concurrency, "samples": len(samples_ns)},
            "metrics": stats,
        }
        write_benchmark_results(tier="host", name="concurrency_load", payload=payload, raw_samples_ns=samples_ns)
        return payload
    finally:
        await srv.stop()


if __name__ == "__main__":
    res = asyncio.run(run_concurrency_benchmark(BenchmarkConfig()))
    print(res["metrics"])
