#!/usr/bin/env bash
set -euo pipefail

PID_FILE="${QNX_QEMU_PID_FILE:-}"
if [[ -z "$PID_FILE" ]]; then
    echo "ERROR: QNX_QEMU_PID_FILE is not set. Cannot verify or stop QEMU process." >&2
    exit 1
fi

if [[ ! -f "$PID_FILE" ]]; then
    echo "ERROR: PID file not found: $PID_FILE (QEMU not tracked or already stopped)." >&2
    exit 1
fi

pid="$(cat "$PID_FILE")"
if [[ -z "$pid" ]] || ! kill -0 "$pid" 2>/dev/null; then
    echo "ERROR: No running QEMU process for PID '$pid'." >&2
    rm -f "$PID_FILE"
    exit 1
fi

echo "Stopping QEMU process PID $pid..."
kill -TERM "$pid"
rm -f "$PID_FILE"
echo "QEMU process $pid signaled to stop."
