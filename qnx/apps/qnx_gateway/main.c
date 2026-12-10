#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "surgisim/common/lifecycle.h"
#include "surgisim/common/time_util.h"
#include "surgisim/config/runtime_config.h"
#include "surgisim/ipc/qnx_ipc.h"
#include "surgisim/logging/logger.h"
#include "surgisim/protocol/ipc_messages.h"

int main(int argc, char **argv) {
    char cfg_path[SURGISIM_MAX_PATH_LEN];
    surgisim_runtime_config_t cfg;
    surgisim_lifecycle_t lc;
    surgisim_ipc_client_t cli;
    surgisim_ipc_envelope_t req, resp;
    surgisim_status_t st;
    uint64_t now_ns = 0ULL;
    uint32_t plen;

    st = surgisim_runtime_config_resolve_path(argc, argv, cfg_path, sizeof(cfg_path));
    if (st != SURGISIM_OK) {
        fprintf(stderr, "qnx_gateway: config path missing (%s)\n", surgisim_status_str(st));
        return EXIT_FAILURE;
    }
    st = surgisim_runtime_config_load(cfg_path, &cfg);
    if (st != SURGISIM_OK) {
        fprintf(stderr, "qnx_gateway: config load failed (%s)\n", surgisim_status_str(st));
        return EXIT_FAILURE;
    }
    (void)surgisim_logger_init("qnx_gateway", cfg.log_level);

    if (surgisim_lifecycle_init(&lc, SURGISIM_PROC_GATEWAY, "qnx_gateway") != SURGISIM_OK ||
        surgisim_lifecycle_install_signals(&lc) != SURGISIM_OK) {
        return EXIT_FAILURE;
    }

    st = surgisim_ipc_client_connect(&cli, cfg.supervisor_service_name);
    if (st != SURGISIM_OK) {
        surgisim_log_event(SURGISIM_LOG_CRITICAL, "ipc", NULL, st, "Failed to connect to supervisor");
        surgisim_lifecycle_cleanup(&lc);
        return EXIT_FAILURE;
    }

    (void)surgisim_monotonic_ns(&now_ns);
    memset(&req, 0, sizeof(req));
    plen = (uint32_t)(sizeof(surgisim_ipc_ping_t) - sizeof(surgisim_ipc_header_t));
    surgisim_ipc_init_header(&req.header, SURGISIM_MSG_PING, plen, 1U, 1001ULL);
    snprintf(req.ping.sender_name, sizeof(req.ping.sender_name), "%s", "qnx_gateway");
    req.ping.timestamp_ns = now_ns;

    st = surgisim_ipc_client_send_recv(
        &cli, &req, sizeof(surgisim_ipc_ping_t), &resp, cfg.max_message_bytes, cfg.ipc_timeout_ms
    );
    if (st != SURGISIM_OK || resp.header.msg_type != SURGISIM_MSG_PONG) {
        surgisim_log_event(SURGISIM_LOG_ERROR, "ipc", "1001", st, "Supervisor PING failed");
        surgisim_ipc_client_close(&cli);
        surgisim_lifecycle_cleanup(&lc);
        return EXIT_FAILURE;
    }

    surgisim_log_event(SURGISIM_LOG_INFO, "ipc", "1001", SURGISIM_OK, "qnx_gateway verified native IPC PONG from supervisor");
    surgisim_ipc_client_close(&cli);
    surgisim_lifecycle_cleanup(&lc);
    return EXIT_SUCCESS;
}
