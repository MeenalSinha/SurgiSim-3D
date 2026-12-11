# Known Limitations

1. **Native QNX 8.0 / QEMU Execution Pending:** QNX SDP 8.0 (`qcc`, `mkqnximage`) and QEMU are not installed on the verification host; native QNX binaries, `MsgSend`/`MsgReceive` IPC, and `SCHED_FIFO` jitter remain **BLOCKED** until run on a licensed QNX environment.
2. **Docker Daemon Offline on Verification Host:** `docker compose config -q` validated cleanly, while live `docker compose up --build` requires starting Docker Desktop's daemon.
3. **Research Boundary:** Synthetic anatomical coordinates and mathematical risk scoring only — not a clinically validated medical device.
4. **License Selection Pending:** Repository awaits owner selection of a root `LICENSE` file.
