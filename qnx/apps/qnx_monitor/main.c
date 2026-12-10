#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "surgisim/common/lifecycle.h"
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
    uint32_t plen;

    st = surgisim_runtime_config_resolve_path(argc, argv, cfg_path, sizeof(cfg_path));
    if (st != SURGISIM_OK) {
        fprintf(stderr, "qnx_monitor: config path missing (%s)\n", surgisim_status_str(st));
        return EXIT_FAILURE;
    }
    st = surgisim_runtime_config_load(cfg_path, &cfg);
    if (st != SURGISIM_OK) {
        fprintf(stderr, "qnx_monitor: config load failed (%s)\n", surgisim_status_str(st));
        return EXIT_FAILURE;
    }
    (void)surgisim_logger_init("qnx_monitor", cfg.log_level);

    if (surgisim_lifecycle_init(&lc, SURGISIM_PROC_MONITOR, "qnx_monitor") != SURGISIM_OK ||
        surgisim_lifecycle_install_signals(&lc) != SURGISIM_OK) {
        return EXIT_FAILURE;
    }

    st = surgisim_ipc_client_connect(&cli, cfg.supervisor_service_name);
    if (st != SURGISIM_OK) {
        surgisim_log_event(SURGISIM_LOG_ERROR, "health", NULL, st, "Supervisor unavailable during health query");
        surgisim_lifecycle_cleanup(&lc);
        return EXIT_FAILURE;
    }

    memset(&req, 0, sizeof(req));
    plen = (uint32_t)(sizeof(surgisim_ipc_health_req_t) - sizeof(surgisim_ipc_header_t));
    surgisim_ipc_init_header(&req.header, SURGISIM_MSG_HEALTH_REQUEST, plen, 1U, 2001ULL);
    snprintf(req.health_req.requester_name, sizeof(req.health_req.requester_name), "%s", "qnx_monitor");

    st = surgisim_ipc_client_send_recv(
        &cli, &req, sizeof(surgisim_ipc_health_req_t), &resp, cfg.max_message_bytes, cfg.ipc_timeout_ms
    );
    if (st != SURGISIM_OK || resp.header.msg_type != SURGISIM_MSG_HEALTH_RESPONSE || resp.health_resp.ready == 0U) {
        surgisim_log_event(SURGISIM_LOG_ERROR, "health", "2001", st, "Supervisor health query failed");
        surgisim_ipc_client_close(&cli);
        surgisim_lifecycle_cleanup(&lc);
        return EXIT_FAILURE;
    }

    surgisim_log_event(SURGISIM_LOG_INFO, "health", "2001", SURGISIM_OK, "qnx_monitor confirmed supervisor READY");
    surgisim_ipc_client_close(&cli);
    surgisim_lifecycle_cleanup(&lc);
    return EXIT_SUCCESS;
}
