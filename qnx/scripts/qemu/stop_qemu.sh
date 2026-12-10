#!/usr/bin/env bash
set -euo pipefail

PID_FILE="${QNX_QEMU_PID_FILE:-}"
if [[ -n "$PID_FILE" && -f "$PID_FILE" ]]; then
    pid="$(cat "$PID_FILE")"
    if kill -0 "$pid" 2>/dev/null; then
        echo "Stopping QEMU process PID $pid..."
        kill -TERM "$pid"
        exit 0
    fi
fi

echo "No PID file configured or running; if QEMU was launched interactively via mkqnximage --run, shut down cleanly from the QNX shell ('shutdown')."
