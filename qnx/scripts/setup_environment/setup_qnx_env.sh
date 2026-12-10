#!/usr/bin/env bash
# Project-local QNX SDP 8.0 environment initializer (Bash / Ubuntu / WSL2)
# Usage: QNX_SDP_ROOT=/path/to/qnx800 source qnx/scripts/setup_environment/setup_qnx_env.sh

if [[ -z "${QNX_SDP_ROOT:-}" ]]; then
    echo "ERROR: QNX_SDP_ROOT is not set." >&2
    echo "Example: QNX_SDP_ROOT=\"\$HOME/qnx800\" source qnx/scripts/setup_environment/setup_qnx_env.sh" >&2
    return 1 2>/dev/null || exit 1
fi

ENV_SCRIPT="${QNX_SDP_ROOT}/qnxsdp-env.sh"
if [[ ! -f "$ENV_SCRIPT" ]]; then
    echo "ERROR: Could not find ${ENV_SCRIPT}." >&2
    return 1 2>/dev/null || exit 1
fi

# shellcheck disable=SC1090
source "$ENV_SCRIPT"
echo "Initialized QNX SDP 8.0 from ${QNX_SDP_ROOT}"
