#ifndef SURGISIM_IPC_QNX_IPC_H
#define SURGISIM_IPC_QNX_IPC_H

#include <stdint.h>
#include "surgisim/protocol/ipc_messages.h"
#include "surgisim/status/status_codes.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    void *attach_handle; /* name_attach_t * on QNX */
    int chid;
    char service_name[SURGISIM_IPC_MAX_TEXT];
    uint32_t last_peer_pid;
    uint32_t last_peer_uid;
    bool last_peer_valid;
} surgisim_ipc_server_t;

typedef struct {
    int coid;
    char service_name[SURGISIM_IPC_MAX_TEXT];
} surgisim_ipc_client_t;

/* Server-side QNX native channel & name_attach */
surgisim_status_t surgisim_ipc_server_open(
    surgisim_ipc_server_t *srv,
    const char *service_name
);

/*
 * Receive a message on the QNX channel. Handles _IO_CONNECT from name_open()
 * and disconnect/unblock pulses internally.
 */
surgisim_status_t surgisim_ipc_server_receive(
    surgisim_ipc_server_t *srv,
    surgisim_ipc_envelope_t *out_env,
    uint32_t max_message_bytes,
    int *out_rcvid
);

surgisim_status_t surgisim_ipc_server_reply(
    int rcvid,
    int32_t reply_status,
    const void *reply_buf,
    uint32_t reply_len
);

void surgisim_ipc_server_close(surgisim_ipc_server_t *srv);

/* Client-side QNX native name_open + TimerTimeout-bounded MsgSend */
surgisim_status_t surgisim_ipc_client_connect(
    surgisim_ipc_client_t *cli,
    const char *service_name
);

surgisim_status_t surgisim_ipc_client_send_recv(
    surgisim_ipc_client_t *cli,
    const surgisim_ipc_envelope_t *req,
    uint32_t req_bytes,
    surgisim_ipc_envelope_t *resp,
    uint32_t resp_max_bytes,
    uint32_t timeout_ms
);

void surgisim_ipc_client_close(surgisim_ipc_client_t *cli);

#ifdef __cplusplus
}
#endif

#endif /* SURGISIM_IPC_QNX_IPC_H */
