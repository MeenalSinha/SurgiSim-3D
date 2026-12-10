#ifndef SURGISIM_PROTOCOL_IPC_MESSAGES_H
#define SURGISIM_PROTOCOL_IPC_MESSAGES_H

#include <stdbool.h>
#include <stdint.h>
#include "surgisim/status/status_codes.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Legitimate centralized protocol invariants */
#define SURGISIM_IPC_MAGIC         0x53525431U /* "SRT1" */
#define SURGISIM_IPC_PROTO_VERSION 1U
#define SURGISIM_IPC_MAX_TEXT      64U

typedef enum {
    SURGISIM_MSG_PING             = 1,
    SURGISIM_MSG_PONG             = 2,
    SURGISIM_MSG_HEALTH_REQUEST   = 3,
    SURGISIM_MSG_HEALTH_RESPONSE  = 4,
    SURGISIM_MSG_SHUTDOWN_REQUEST = 5,
    SURGISIM_MSG_ERROR_RESPONSE   = 6
} surgisim_msg_type_t;

typedef enum {
    SURGISIM_STATE_INIT     = 0,
    SURGISIM_STATE_READY    = 1,
    SURGISIM_STATE_DEGRADED = 2,
    SURGISIM_STATE_STOPPING = 3
} surgisim_proc_state_t;

typedef struct {
    uint32_t magic;
    uint16_t protocol_version;
    uint16_t msg_type;
    uint32_t payload_len;
    uint32_t sequence_num;
    uint64_t correlation_id;
    uint32_t reserved;
} surgisim_ipc_header_t;

typedef struct {
    surgisim_ipc_header_t header;
    char sender_name[SURGISIM_IPC_MAX_TEXT];
    uint64_t timestamp_ns;
} surgisim_ipc_ping_t;

typedef struct {
    surgisim_ipc_header_t header;
    char responder_name[SURGISIM_IPC_MAX_TEXT];
    uint64_t timestamp_ns;
    uint32_t proc_state;
} surgisim_ipc_pong_t;

typedef struct {
    surgisim_ipc_header_t header;
    char requester_name[SURGISIM_IPC_MAX_TEXT];
} surgisim_ipc_health_req_t;

typedef struct {
    surgisim_ipc_header_t header;
    char service_name[SURGISIM_IPC_MAX_TEXT];
    char policy_version[32];
    uint32_t proc_state;
    uint32_t ready;
    uint64_t uptime_ns;
    uint64_t requests_handled;
} surgisim_ipc_health_resp_t;

typedef struct {
    surgisim_ipc_header_t header;
    int32_t error_code;
    char detail[SURGISIM_IPC_MAX_TEXT];
} surgisim_ipc_error_resp_t;

typedef union {
    surgisim_ipc_header_t      header;
    surgisim_ipc_ping_t        ping;
    surgisim_ipc_pong_t        pong;
    surgisim_ipc_health_req_t  health_req;
    surgisim_ipc_health_resp_t health_resp;
    surgisim_ipc_error_resp_t  error_resp;
} surgisim_ipc_envelope_t;

/* Compile-time ABI/layout checks */
_Static_assert(sizeof(surgisim_ipc_header_t) == 32U, "IPC header size must be 32 bytes");
_Static_assert(sizeof(surgisim_ipc_envelope_t) <= 65536U, "IPC envelope must fit bounded max message size");

surgisim_status_t surgisim_ipc_init_header(
    surgisim_ipc_header_t *hdr,
    surgisim_msg_type_t type,
    uint32_t payload_len,
    uint32_t sequence_num,
    uint64_t correlation_id
);

surgisim_status_t surgisim_ipc_validate_header(
    const surgisim_ipc_header_t *hdr,
    uint32_t max_message_bytes,
    uint32_t expected_min_payload
);

surgisim_status_t surgisim_ipc_validate_envelope(
    const surgisim_ipc_envelope_t *env,
    uint32_t received_bytes,
    uint32_t max_message_bytes
);

#ifdef __cplusplus
}
#endif

#endif /* SURGISIM_PROTOCOL_IPC_MESSAGES_H */
