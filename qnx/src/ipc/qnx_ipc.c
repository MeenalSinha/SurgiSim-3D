#include "surgisim/ipc/qnx_ipc.h"
#include <errno.h>
#include <stdio.h>
#include <string.h>

#ifdef __QNX__
#include <sys/dispatch.h>
#include <sys/iofunc.h>
#include <sys/neutrino.h>
#include <time.h>

surgisim_status_t surgisim_ipc_server_open(
    surgisim_ipc_server_t *srv,
    const char *service_name
) {
    name_attach_t *attach;

    if (srv == NULL || service_name == NULL || service_name[0] == '\0') {
        return SURGISIM_ERR_INVALID_ARG;
    }
    memset(srv, 0, sizeof(*srv));
    srv->chid = -1;

    attach = name_attach(NULL, service_name, 0);
    if (attach == NULL) {
        return SURGISIM_ERR_IPC_CONNECT;
    }
    srv->attach_handle = attach;
    srv->chid = attach->chid;
    snprintf(srv->service_name, sizeof(srv->service_name), "%s", service_name);
    return SURGISIM_OK;
}

surgisim_status_t surgisim_ipc_server_receive(
    surgisim_ipc_server_t *srv,
    surgisim_ipc_envelope_t *out_env,
    uint32_t max_message_bytes,
    int *out_rcvid
) {
    struct _msg_info info;
    int rcvid;

    if (srv == NULL || srv->chid < 0 || out_env == NULL || out_rcvid == NULL) {
        return SURGISIM_ERR_INVALID_ARG;
    }

    for (;;) {
        memset(out_env, 0, sizeof(*out_env));
        rcvid = MsgReceive(srv->chid, out_env, sizeof(*out_env), &info);
        if (rcvid == -1) {
            if (errno == EINTR) {
                return SURGISIM_ERR_SHUTDOWN;
            }
            return SURGISIM_ERR_IPC_RECEIVE;
        }
        if (rcvid == 0) {
            const struct _pulse *pulse = (const struct _pulse *)out_env;
            if (pulse->code == _PULSE_CODE_DISCONNECT) {
                ConnectDetach(pulse->scoid);
            }
            /* Ignore _PULSE_CODE_UNBLOCK and continue receive loop */
            continue;
        }
        /* Handle name_open() _IO_CONNECT handshake with length check */
        if (out_env->header.magic != SURGISIM_IPC_MAGIC) {
            if (info.msglen >= (int)sizeof(struct _io_connect)) {
                const struct _io_connect *io_msg = (const struct _io_connect *)out_env;
                if (io_msg->type == _IO_CONNECT) {
                    MsgReply(rcvid, EOK, NULL, 0);
                    continue;
                }
            }
            MsgError(rcvid, EINVAL);
            return SURGISIM_ERR_PROTOCOL_INVALID;
        }

        if (info.msglen < 0) {
            MsgError(rcvid, EBADMSG);
            return SURGISIM_ERR_PROTOCOL_INVALID;
        }

        surgisim_status_t vst = surgisim_ipc_validate_envelope(
            out_env, (uint32_t)info.msglen, max_message_bytes
        );
        if (vst != SURGISIM_OK) {
            MsgError(rcvid, EBADMSG);
            return vst;
        }

        *out_rcvid = rcvid;
        srv->last_peer_pid = (uint32_t)info.pid;
        srv->last_peer_valid = false;
        {
            struct _client_info cinfo;
            if (ConnectClientInfo(info.scoid, &cinfo, 0) == 0) {
                srv->last_peer_uid = (uint32_t)cinfo.cred.euid;
                srv->last_peer_valid = true;
            }
        }
        return SURGISIM_OK;
    }
}

surgisim_status_t surgisim_ipc_server_reply(
    int rcvid,
    int32_t reply_status,
    const void *reply_buf,
    uint32_t reply_len
) {
    if (rcvid <= 0) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    if (MsgReply(rcvid, reply_status, reply_buf, reply_len) == -1) {
        return SURGISIM_ERR_IPC_REPLY;
    }
    return SURGISIM_OK;
}

void surgisim_ipc_server_close(surgisim_ipc_server_t *srv) {
    if (srv != NULL && srv->attach_handle != NULL) {
        name_detach((name_attach_t *)srv->attach_handle, 0);
        srv->attach_handle = NULL;
        srv->chid = -1;
    }
}

surgisim_status_t surgisim_ipc_client_connect(
    surgisim_ipc_client_t *cli,
    const char *service_name
) {
    int coid;

    if (cli == NULL || service_name == NULL || service_name[0] == '\0') {
        return SURGISIM_ERR_INVALID_ARG;
    }
    memset(cli, 0, sizeof(*cli));
    cli->coid = -1;

    coid = name_open(service_name, 0);
    if (coid == -1) {
        return SURGISIM_ERR_IPC_CONNECT;
    }
    cli->coid = coid;
    snprintf(cli->service_name, sizeof(cli->service_name), "%s", service_name);
    return SURGISIM_OK;
}

surgisim_status_t surgisim_ipc_client_send_recv(
    surgisim_ipc_client_t *cli,
    const surgisim_ipc_envelope_t *req,
    uint32_t req_bytes,
    surgisim_ipc_envelope_t *resp,
    uint32_t resp_max_bytes,
    uint32_t timeout_ms
) {
    uint64_t timeout_ns;
    long rc;

    if (cli == NULL || cli->coid < 0 || req == NULL || resp == NULL || timeout_ms == 0U) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    if (surgisim_ipc_validate_envelope(req, req_bytes, resp_max_bytes) != SURGISIM_OK) {
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }

    timeout_ns = (uint64_t)timeout_ms * 1000000ULL;
    /* One-shot timeout bounding both SEND-blocked and REPLY-blocked states */
    if (TimerTimeout(CLOCK_MONOTONIC, _NTO_TIMEOUT_SEND | _NTO_TIMEOUT_REPLY, NULL, &timeout_ns, NULL) == -1) {
        return SURGISIM_ERR_IPC_TIMEOUT;
    }

    memset(resp, 0, sizeof(*resp));
    rc = MsgSend(cli->coid, req, req_bytes, resp, sizeof(*resp));
    if (rc == -1) {
        if (errno == ETIMEDOUT) {
            return SURGISIM_ERR_IPC_TIMEOUT;
        }
        return SURGISIM_ERR_IPC_SEND;
    }

    if (resp->header.magic != SURGISIM_IPC_MAGIC ||
        resp->header.correlation_id != req->header.correlation_id ||
        resp->header.sequence_num != req->header.sequence_num) {
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }

    return surgisim_ipc_validate_header(&resp->header, resp_max_bytes, 0U);
}

void surgisim_ipc_client_close(surgisim_ipc_client_t *cli) {
    if (cli != NULL && cli->coid >= 0) {
        name_close(cli->coid);
        cli->coid = -1;
    }
}

#else
/* Non-QNX host stubs: return SURGISIM_ERR_NOT_READY honestly (no fake IPC) */
surgisim_status_t surgisim_ipc_server_open(surgisim_ipc_server_t *srv, const char *service_name) {
    (void)srv; (void)service_name;
    return SURGISIM_ERR_NOT_READY;
}
surgisim_status_t surgisim_ipc_server_receive(surgisim_ipc_server_t *srv, surgisim_ipc_envelope_t *out_env, uint32_t max_message_bytes, int *out_rcvid) {
    (void)srv; (void)out_env; (void)max_message_bytes; (void)out_rcvid;
    return SURGISIM_ERR_NOT_READY;
}
surgisim_status_t surgisim_ipc_server_reply(int rcvid, int32_t reply_status, const void *reply_buf, uint32_t reply_len) {
    (void)rcvid; (void)reply_status; (void)reply_buf; (void)reply_len;
    return SURGISIM_ERR_NOT_READY;
}
void surgisim_ipc_server_close(surgisim_ipc_server_t *srv) { (void)srv; }
surgisim_status_t surgisim_ipc_client_connect(surgisim_ipc_client_t *cli, const char *service_name) {
    (void)cli; (void)service_name;
    return SURGISIM_ERR_NOT_READY;
}
surgisim_status_t surgisim_ipc_client_send_recv(surgisim_ipc_client_t *cli, const surgisim_ipc_envelope_t *req, uint32_t req_bytes, surgisim_ipc_envelope_t *resp, uint32_t resp_max_bytes, uint32_t timeout_ms) {
    (void)cli; (void)req; (void)req_bytes; (void)resp; (void)resp_max_bytes; (void)timeout_ms;
    return SURGISIM_ERR_NOT_READY;
}
void surgisim_ipc_client_close(surgisim_ipc_client_t *cli) { (void)cli; }
#endif
