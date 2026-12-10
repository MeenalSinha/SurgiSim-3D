#!/usr/bin/env bash
set -euo pipefail

echo "=== SurgiSim-RT QNX 8.0 Environment Check ==="
missing=0

for var in QNX_HOST QNX_TARGET QNX_CONFIGURATION; do
    val="${!var:-}"
    if [[ -z "$val" ]]; then
        echo "[MISSING] $var is not set"
        missing=1
    else
        echo "[OK]      $var=$val"
    fi
done

for cmd in qcc q++ make mkqnximage qemu-system-x86_64; do
    if command -v "$cmd" >/dev/null 2>&1; then
        echo "[OK]      $cmd -> $(command -v "$cmd")"
    else
        echo "[MISSING] $cmd not found on PATH"
        missing=1
    fi
done

if [[ $missing -ne 0 ]]; then
    echo ""
    echo "ERROR: QNX 8.0 toolchain or QEMU is not configured."
    echo "Run: source qnx/scripts/setup_environment/setup_qnx_env.sh"
    exit 1
fi

echo ""
qcc -V 2>&1 || true
qemu-system-x86_64 --version 2>&1 || true
echo "Environment check PASSED."
