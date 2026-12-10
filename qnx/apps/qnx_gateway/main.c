#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "surgisim/common/lifecycle.h"
#include "surgisim/common/time_util.h"
#include "surgisim/config/runtime_config.h"
#include "surgisim/crypto/hmac_sha256.h"
#include "surgisim/gateway/tcp_bridge.h"
#include "surgisim/ipc/qnx_ipc.h"
#include "surgisim/logging/logger.h"
#include "surgisim/protocol/ipc_messages.h"

#ifdef __QNX__
#include <arpa/inet.h>
#include <errno.h>
#include <netinet/in.h>
#include <sys/socket.h>
#include <unistd.h>

static int recv_exact(int fd, uint8_t *buf, size_t len) {
    size_t got = 0U;
    while (got < len) {
        ssize_t n = recv(fd, buf + got, len - got, 0);
        if (n <= 0) {
            return -1;
        }
        got += (size_t)n;
    }
    return 0;
}

static int send_all(int fd, const uint8_t *buf, size_t len) {
    size_t sent = 0U;
    while (sent < len) {
        ssize_t n = send(fd, buf + sent, len - sent, 0);
        if (n <= 0) {
            return -1;
        }
        sent += (size_t)n;
    }
    return 0;
}

static int run_tcp_gateway_loop(
    const surgisim_runtime_config_t *cfg,
    surgisim_ipc_client_t *cli,
    surgisim_lifecycle_t *lc,
    const uint8_t *hmac_key,
    size_t hmac_key_len
) {
    int srv_fd = -1;
    int opt = 1;
    struct sockaddr_in addr;

    srv_fd = socket(AF_INET, SOCK_STREAM, 0);
    if (srv_fd < 0) {
        surgisim_log_event(SURGISIM_LOG_CRITICAL, "tcp_gateway", NULL, SURGISIM_ERR_IO, "socket() failed");
        return EXIT_FAILURE;
    }
    (void)setsockopt(srv_fd, SOL_SOCKET, SO_REUSEADDR, &opt, sizeof(opt));

    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_port = htons((uint16_t)cfg->tcp_listen_port);
    if (inet_pton(AF_INET, cfg->tcp_listen_host, &addr.sin_addr) != 1) {
        close(srv_fd);
        surgisim_log_event(SURGISIM_LOG_CRITICAL, "tcp_gateway", NULL, SURGISIM_ERR_CONFIG_INVALID, "Invalid tcp_listen_host");
        return EXIT_FAILURE;
    }

    if (bind(srv_fd, (struct sockaddr *)&addr, sizeof(addr)) < 0 || listen(srv_fd, 8) < 0) {
        close(srv_fd);
        surgisim_log_event(SURGISIM_LOG_CRITICAL, "tcp_gateway", NULL, SURGISIM_ERR_IO, "bind/listen failed");
        return EXIT_FAILURE;
    }

    surgisim_log_event(SURGISIM_LOG_INFO, "tcp_gateway", NULL, SURGISIM_OK, "QNX TCP-to-IPC gateway listening");

    while (!surgisim_lifecycle_stop_requested(lc)) {
        int client_fd = accept(srv_fd, NULL, NULL);
        if (client_fd < 0) {
            if (errno == EINTR) continue;
            break;
        }

        while (!surgisim_lifecycle_stop_requested(lc)) {
            uint8_t frame[SURGISIM_SRT1_HEADER_BYTES + 8192U + SURGISIM_SRT1_HMAC_BYTES];
            uint8_t out_frame[SURGISIM_SRT1_HEADER_BYTES + 4096U + SURGISIM_SRT1_HMAC_BYTES];
            uint16_t mtype = 0U;
            uint32_t plen = 0U, ipc_size = 0U;
            size_t total_len = 0U, out_len = 0U;
            char req_id[64];
            surgisim_ipc_envelope_t ipc_req, ipc_resp;
            surgisim_status_t st;

            if (recv_exact(client_fd, frame, SURGISIM_SRT1_HEADER_BYTES) != 0) {
                break;
            }
            if (surgisim_srt1_decode_header(frame, cfg->max_message_bytes, &mtype, &plen) != SURGISIM_OK) {
                surgisim_log_event(SURGISIM_LOG_WARN, "tcp_gateway", NULL, SURGISIM_ERR_PROTOCOL_INVALID, "Invalid SRT1 header");
                break;
            }
            if ((size_t)SURGISIM_SRT1_HEADER_BYTES + (size_t)plen + SURGISIM_SRT1_HMAC_BYTES > sizeof(frame)) {
                break;
            }
            if (recv_exact(client_fd, frame + SURGISIM_SRT1_HEADER_BYTES, (size_t)plen + SURGISIM_SRT1_HMAC_BYTES) != 0) {
                break;
            }
            total_len = (size_t)SURGISIM_SRT1_HEADER_BYTES + (size_t)plen + SURGISIM_SRT1_HMAC_BYTES;

            st = surgisim_srt1_translate_request_to_ipc(
                frame, total_len, hmac_key, hmac_key_len, cfg->max_message_bytes,
                &ipc_req, &ipc_size, req_id, sizeof(req_id)
            );
            if (st != SURGISIM_OK) {
                surgisim_log_event(SURGISIM_LOG_WARN, "tcp_gateway", NULL, st, "SRT1 HMAC/JSON validation failed");
                break;
            }

            st = surgisim_ipc_client_send_recv(
                cli, &ipc_req, ipc_size, &ipc_resp, cfg->max_message_bytes, cfg->ipc_timeout_ms
            );
            if (st != SURGISIM_OK) {
                surgisim_log_event(SURGISIM_LOG_ERROR, "ipc", req_id, st, "Supervisor IPC forward failed");
                break;
            }

            st = surgisim_srt1_encode_ipc_response(
                &ipc_resp, req_id, ipc_req.header.sequence_num, cfg->decision_deadline_ns,
                hmac_key, hmac_key_len, cfg->max_message_bytes,
                out_frame, sizeof(out_frame), &out_len
            );
            if (st != SURGISIM_OK || send_all(client_fd, out_frame, out_len) != 0) {
                break;
            }
        }
        close(client_fd);
    }

    close(srv_fd);
    return EXIT_SUCCESS;
}
#endif

static bool has_flag(int argc, char **argv, const char *flag) {
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], flag) == 0) return true;
    }
    return false;
}

int main(int argc, char **argv) {
    char cfg_path[SURGISIM_MAX_PATH_LEN];
    surgisim_runtime_config_t cfg;
    surgisim_lifecycle_t lc;
    surgisim_ipc_client_t cli;
    surgisim_ipc_envelope_t req, resp;
    surgisim_status_t st;
    uint64_t now_ns = 0ULL;
    uint32_t plen;
    const char *hmac_env = NULL;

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

    if (!has_flag(argc, argv, "--ping")) {
        hmac_env = getenv(cfg.hmac_key_env_var);
        if (hmac_env == NULL || strlen(hmac_env) < SURGISIM_HMAC_MIN_KEY_BYTES) {
            surgisim_log_event(SURGISIM_LOG_CRITICAL, "security", NULL, SURGISIM_ERR_CONFIG_INVALID,
                               "HMAC key env var missing or shorter than 32 bytes; refusing to start TCP gateway");
            surgisim_lifecycle_cleanup(&lc);
            return EXIT_FAILURE;
        }
    }

    st = surgisim_ipc_client_connect(&cli, cfg.supervisor_service_name);
    if (st != SURGISIM_OK) {
        surgisim_log_event(SURGISIM_LOG_CRITICAL, "ipc", NULL, st, "Failed to connect to supervisor");
        surgisim_lifecycle_cleanup(&lc);
        return EXIT_FAILURE;
    }

    if (has_flag(argc, argv, "--ping")) {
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

#ifdef __QNX__
    int rc = run_tcp_gateway_loop(&cfg, &cli, &lc, (const uint8_t *)hmac_env, strlen(hmac_env));
    surgisim_ipc_client_close(&cli);
    surgisim_lifecycle_cleanup(&lc);
    return rc;
#else
    surgisim_log_event(SURGISIM_LOG_CRITICAL, "tcp_gateway", NULL, SURGISIM_ERR_NOT_READY,
                       "TCP-to-QNX-IPC runtime requires QNX Neutrino OS");
    surgisim_ipc_client_close(&cli);
    surgisim_lifecycle_cleanup(&lc);
    return EXIT_FAILURE;
#endif
}
