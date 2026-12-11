# Known Limitations (`v2.2.0`)

1. **Native QNX 8.0 / QEMU Execution Blocked on Build Host:** `qcc`, `mkqnximage`, and `qemu-system-x86_64` are not installed on the Windows 11 verification host; native QNX cross-compilation, QEMU boot, and NFR-004/005/007 QNX measurements remain **BLOCKED**.
2. **Docker Daemon Offline on Build Host:** `docker compose config -q` validated cleanly, while live `docker compose up --build` is **BLOCKED** because Docker Desktop's Linux Engine daemon is not running on this host.
3. **Project License Pending Owner Decision:** No root `LICENSE` file has been selected.
4. **Python `python-jose`/`ecdsa` Advisory:** `pip_audit` flags `PYSEC-2026-4298` / `PYSEC-2026-1325` with no upstream fix; ECDSA is unreachable because `Settings.jwt_algorithm` enforces `HS256`.
5. **Research Boundary:** Uses synthetic anatomical models and deterministic/mathematical risk scoring; not a clinically validated medical device.
