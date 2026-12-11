#!/usr/bin/env bash
set -euo pipefail

# SurgiSim-RT QNX 8.0 QEMU Launch Script (Requires licensed QNX SDP 8.0)

if [[ -z "${QNX_QEMU_IMAGE_DIR:-}" ]]; then
    echo "ERROR: QNX_QEMU_IMAGE_DIR is not set (path to unpacked QNX 8.0 Quick Start QEMU directory)." >&2
    exit 1
fi
if [[ ! -d "${QNX_QEMU_IMAGE_DIR}" ]]; then
    echo "ERROR: Directory does not exist: ${QNX_QEMU_IMAGE_DIR}" >&2
    exit 1
fi

command -v mkqnximage >/dev/null 2>&1 || { echo "ERROR: mkqnximage not found. Source qnxsdp-env.sh first." >&2; exit 1; }
command -v qemu-system-x86_64 >/dev/null 2>&1 || { echo "ERROR: qemu-system-x86_64 not found." >&2; exit 1; }

PID_FILE="${QNX_QEMU_PID_FILE:-${QNX_QEMU_IMAGE_DIR}/surgisim_qemu.pid}"
LOG_FILE="${QNX_QEMU_LOG_FILE:-${QNX_QEMU_IMAGE_DIR}/surgisim_qemu.log}"
TARGET_HOST="${QNX_GATEWAY_HOST:-127.0.0.1}"
TARGET_PORT="${QNX_GATEWAY_PORT:-9400}"
WAIT_SECONDS="${QNX_QEMU_WAIT_SECONDS:-45}"
QEMU_PID=""
STARTUP_COMPLETE=0

cleanup_on_failure() {
    if [[ "$STARTUP_COMPLETE" -eq 0 && -n "$QEMU_PID" ]]; then
        pkill -TERM -P "$QEMU_PID" 2>/dev/null || true
        kill -TERM "$QEMU_PID" 2>/dev/null || true
        sleep 1
        pkill -KILL -P "$QEMU_PID" 2>/dev/null || true
        kill -KILL "$QEMU_PID" 2>/dev/null || true
        rm -f "$PID_FILE"
    fi
}
trap cleanup_on_failure ERR INT TERM

if [[ -f "$PID_FILE" ]]; then
    old_pid="$(cat "$PID_FILE" || true)"
    if [[ -n "$old_pid" ]] && kill -0 "$old_pid" 2>/dev/null; then
        echo "ERROR: QEMU is already running under PID $old_pid ($PID_FILE)." >&2
        exit 1
    fi
    rm -f "$PID_FILE"
fi

echo "Starting QNX 8.0 QEMU target from ${QNX_QEMU_IMAGE_DIR} (log: ${LOG_FILE})..."
cd "${QNX_QEMU_IMAGE_DIR}"
mkqnximage --run >"${LOG_FILE}" 2>&1 &
QEMU_PID=$!
echo "$QEMU_PID" > "$PID_FILE"

ready=0
for ((i=1; i<=WAIT_SECONDS; i++)); do
    if ! kill -0 "$QEMU_PID" 2>/dev/null; then
        echo "ERROR: QEMU process exited prematurely. Check ${LOG_FILE}." >&2
        cleanup_on_failure
        exit 1
    fi
    if python3 -c "import socket; s=socket.socket(); s.settimeout(1); s.connect(('${TARGET_HOST}', ${TARGET_PORT})); s.close()" 2>/dev/null; then
        ready=1
        break
    fi
    sleep 1
done

if [[ "$ready" -ne 1 ]]; then
    echo "ERROR: QEMU started (PID $QEMU_PID) but ${TARGET_HOST}:${TARGET_PORT} did not become reachable within ${WAIT_SECONDS}s." >&2
    cleanup_on_failure
    exit 1
fi

STARTUP_COMPLETE=1
trap - ERR INT TERM
echo "QNX 8.0 QEMU target ready (PID ${QEMU_PID}, endpoint ${TARGET_HOST}:${TARGET_PORT})."
