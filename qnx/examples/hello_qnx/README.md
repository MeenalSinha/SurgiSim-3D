# hello_qnx — Minimal QNX 8.0 Verification Program

## Prerequisites
1. QNX SDP 8.0 installed and licensed via QNX Software Center.
2. QNX environment initialized (`source <QNX_SDP_8_0>/qnxsdp-env.sh` or `qnxsdp-env.bat`).

## Build (on QNX-configured shell)
```bash
make
file build/hello_qnx
```

## Execute on QNX 8.0 QEMU Target
Copy `build/hello_qnx` to the running QEMU target (e.g., via `scp` to the target IP) and run:
```sh
./hello_qnx
```
Expected output:
- `Target OS: QNX Neutrino RTOS (compiled with QNX toolchain)`
- `CLOCK_MONOTONIC` timestamp
- Clean exit code `0`.
