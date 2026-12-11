# QNX 8.0 / QEMU Launch Automation

- **Linux / macOS:** `qnx/scripts/qemu/start_qemu.sh` and `stop_qemu.sh`
- **Windows PowerShell:** `qnx/scripts/qemu/start_qemu.ps1` and `stop_qemu.ps1`

Behavior:
1. Validates `QNX_QEMU_IMAGE_DIR`, `mkqnximage`, and `qemu-system-x86_64` before launch.
2. Captures QEMU stdout/stderr to `surgisim_qemu.log` and records PID in `surgisim_qemu.pid`.
3. Probes `${QNX_GATEWAY_HOST}:${QNX_GATEWAY_PORT}` TCP readiness before reporting ready.
4. `stop_qemu` sends `SIGTERM` (with `SIGKILL` fallback after timeout) and removes the PID file.
5. **Current Host Status:** **BLOCKED** (QNX SDP 8.0 and QEMU not installed on this Windows 11 host).
