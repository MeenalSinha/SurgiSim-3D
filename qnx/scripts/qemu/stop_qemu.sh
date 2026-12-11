#!/usr/bin/env bash
set -euo pipefail

# SurgiSim-RT QNX 8.0 QEMU Shutdown Script

PID_FILE="${QNX_QEMU_PID_FILE:-${QNX_QEMU_IMAGE_DIR:-}/surgisim_qemu.pid}"
if [[ -z "$PID_FILE" || "$PID_FILE" == "/surgisim_qemu.pid" ]]; then
    echo "ERROR: Set QNX_QEMU_PID_FILE or QNX_QEMU_IMAGE_DIR to locate QEMU PID file." >&2
    exit 1
fi

if [[ ! -f "$PID_FILE" ]]; then
    echo "ERROR: PID file not found: $PID_FILE (QEMU not tracked or already stopped)." >&2
    exit 1
fi

pid="$(cat "$PID_FILE")"
if [[ -z "$pid" ]] || ! kill -0 "$pid" 2>/dev/null; then
    echo "WARNING: No active QEMU process for PID '$pid'; cleaning stale PID file." >&2
    rm -f "$PID_FILE"
    exit 0
fi

echo "Stopping QEMU process tree rooted at PID $pid..."
pkill -TERM -P "$pid" 2>/dev/null || true
kill -TERM "$pid" 2>/dev/null || true
for _ in $(seq 1 15); do
    if ! kill -0 "$pid" 2>/dev/null; then
        rm -f "$PID_FILE"
        echo "QEMU PID $pid stopped gracefully."
        exit 0
    fi
    sleep 1
done

echo "WARNING: QEMU PID $pid did not exit on SIGTERM; sending SIGKILL to process tree..." >&2
pkill -KILL -P "$pid" 2>/dev/null || true
kill -KILL "$pid" 2>/dev/null || true
rm -f "$PID_FILE"
echo "QEMU PID $pid terminated."
