#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "surgisim/common/lifecycle.h"
#include "surgisim/common/time_util.h"
#include "surgisim/config/policy_config.h"
#include "surgisim/config/runtime_config.h"
#include "surgisim/ipc/qnx_ipc.h"
#include "surgisim/logging/logger.h"
#include "surgisim/protocol/ipc_messages.h"

int main(int argc, char **argv) {
    char cfg_path[SURGISIM_MAX_PATH_LEN];
    surgisim_runtime_config_t cfg;
    surgisim_policy_meta_t policy_meta;
    surgisim_lifecycle_t lc;
    surgisim_ipc_server_t srv;
    surgisim_status_t st;
    uint64_t start_ns = 0ULL, requests_handled = 0ULL;

    st = surgisim_runtime_config_resolve_path(argc, argv, cfg_path, sizeof(cfg_path));
    if (st != SURGISIM_OK) {
        fprintf(stderr, "qnx_supervisor: config path missing (%s)\n", surgisim_status_str(st));
        return EXIT_FAILURE;
    }
    st = surgisim_runtime_config_load(cfg_path, &cfg);
    if (st != SURGISIM_OK) {
        fprintf(stderr, "qnx_supervisor: config load failed (%s)\n", surgisim_status_str(st));
        return EXIT_FAILURE;
    }
    (void)surgisim_logger_init("qnx_supervisor", cfg.log_level);

    st = surgisim_policy_meta_load(cfg.policy_bundle_path, &policy_meta);
    if (st != SURGISIM_OK) {
        surgisim_log_event(SURGISIM_LOG_CRITICAL, "policy", NULL, st, "Policy metadata validation failed");
        return EXIT_FAILURE;
    }

    if (surgisim_lifecycle_init(&lc, SURGISIM_PROC_SUPERVISOR, "qnx_supervisor") != SURGISIM_OK ||
        surgisim_lifecycle_install_signals(&lc) != SURGISIM_OK) {
        surgisim_log_event(SURGISIM_LOG_CRITICAL, "lifecycle", NULL, SURGISIM_ERR_IO, "Lifecycle init failed");
        return EXIT_FAILURE;
    }

    (void)surgisim_monotonic_ns(&start_ns);
    st = surgisim_ipc_server_open(&srv, cfg.supervisor_service_name);
    if (st != SURGISIM_OK) {
        surgisim_log_event(SURGISIM_LOG_CRITICAL, "ipc", NULL, st, "Failed to open supervisor IPC channel");
        surgisim_lifecycle_cleanup(&lc);
        return EXIT_FAILURE;
    }

    surgisim_log_event(SURGISIM_LOG_INFO, "startup", NULL, SURGISIM_OK, "qnx_supervisor ready on native IPC channel");

    while (!surgisim_lifecycle_should_stop(&lc)) {
        surgisim_ipc_envelope_t req, resp;
        int rcvid = -1;
        uint64_t now_ns = 0ULL;

        st = surgisim_ipc_server_receive(&srv, &req, cfg.max_message_bytes, &rcvid);
        if (st == SURGISIM_ERR_SHUTDOWN) {
            break;
        }
        if (st != SURGISIM_OK) {
            surgisim_log_event(SURGISIM_LOG_WARN, "ipc", NULL, st, "Invalid or failed IPC receive");
            continue;
        }

        requests_handled++;
        (void)surgisim_monotonic_ns(&now_ns);
        memset(&resp, 0, sizeof(resp));

        if (req.header.msg_type == SURGISIM_MSG_PING) {
            uint32_t plen = (uint32_t)(sizeof(surgisim_ipc_pong_t) - sizeof(surgisim_ipc_header_t));
            surgisim_ipc_init_header(&resp.header, SURGISIM_MSG_PONG, plen, req.header.sequence_num, req.header.correlation_id);
            snprintf(resp.pong.responder_name, sizeof(resp.pong.responder_name), "%s", "qnx_supervisor");
            resp.pong.timestamp_ns = now_ns;
            resp.pong.proc_state = SURGISIM_STATE_READY;
            st = surgisim_ipc_server_reply(rcvid, 0, &resp, sizeof(surgisim_ipc_pong_t));
        } else if (req.header.msg_type == SURGISIM_MSG_HEALTH_REQUEST) {
            uint32_t plen = (uint32_t)(sizeof(surgisim_ipc_health_resp_t) - sizeof(surgisim_ipc_header_t));
            surgisim_ipc_init_header(&resp.header, SURGISIM_MSG_HEALTH_RESPONSE, plen, req.header.sequence_num, req.header.correlation_id);
            snprintf(resp.health_resp.service_name, sizeof(resp.health_resp.service_name), "%s", cfg.supervisor_service_name);
            snprintf(resp.health_resp.policy_version, sizeof(resp.health_resp.policy_version), "%s", policy_meta.policy_version);
            resp.health_resp.proc_state = SURGISIM_STATE_READY;
            resp.health_resp.ready = 1U;
            resp.health_resp.uptime_ns = (now_ns >= start_ns) ? (now_ns - start_ns) : 0ULL;
            resp.health_resp.requests_handled = requests_handled;
            st = surgisim_ipc_server_reply(rcvid, 0, &resp, sizeof(surgisim_ipc_health_resp_t));
        } else if (req.header.msg_type == SURGISIM_MSG_SHUTDOWN_REQUEST) {
            uint32_t plen = (uint32_t)(sizeof(surgisim_ipc_pong_t) - sizeof(surgisim_ipc_header_t));
            surgisim_ipc_init_header(&resp.header, SURGISIM_MSG_PONG, plen, req.header.sequence_num, req.header.correlation_id);
            snprintf(resp.pong.responder_name, sizeof(resp.pong.responder_name), "%s", "qnx_supervisor");
            resp.pong.timestamp_ns = now_ns;
            resp.pong.proc_state = SURGISIM_STATE_STOPPING;
            st = surgisim_ipc_server_reply(rcvid, 0, &resp, sizeof(surgisim_ipc_pong_t));
            surgisim_lifecycle_request_stop(&lc);
        } else {
            uint32_t plen = (uint32_t)(sizeof(surgisim_ipc_error_resp_t) - sizeof(surgisim_ipc_header_t));
            surgisim_ipc_init_header(&resp.header, SURGISIM_MSG_ERROR_RESPONSE, plen, req.header.sequence_num, req.header.correlation_id);
            resp.error_resp.error_code = SURGISIM_ERR_PROTOCOL_INVALID;
            snprintf(resp.error_resp.detail, sizeof(resp.error_resp.detail), "%s", "Unsupported message type");
            st = surgisim_ipc_server_reply(rcvid, 0, &resp, sizeof(surgisim_ipc_error_resp_t));
        }
        if (st != SURGISIM_OK) {
            surgisim_log_event(SURGISIM_LOG_ERROR, "ipc", NULL, st, "MsgReply failed");
        }
    }

    surgisim_log_event(SURGISIM_LOG_INFO, "shutdown", NULL, SURGISIM_OK, "qnx_supervisor shutting down");
    surgisim_ipc_server_close(&srv);
    surgisim_lifecycle_cleanup(&lc);
    return EXIT_SUCCESS;
}
