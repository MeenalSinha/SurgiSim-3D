#!/usr/bin/env bash
set -euo pipefail

if [[ -z "${QNX_QEMU_IMAGE_DIR:-}" ]]; then
    echo "ERROR: QNX_QEMU_IMAGE_DIR is not set (path to unpacked QNX 8.0 Quick Start QEMU directory)." >&2
    exit 1
fi

if [[ ! -d "${QNX_QEMU_IMAGE_DIR}" ]]; then
    echo "ERROR: Directory does not exist: ${QNX_QEMU_IMAGE_DIR}" >&2
    exit 1
fi

command -v mkqnximage >/dev/null 2>&1 || { echo "ERROR: mkqnximage not found. Source QNX environment first." >&2; exit 1; }

echo "Starting QNX 8.0 QEMU target from ${QNX_QEMU_IMAGE_DIR}..."
cd "${QNX_QEMU_IMAGE_DIR}"
mkqnximage --run
