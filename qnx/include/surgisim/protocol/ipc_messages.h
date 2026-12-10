#ifndef SURGISIM_PROTOCOL_IPC_MESSAGES_H
#define SURGISIM_PROTOCOL_IPC_MESSAGES_H

#include <stdbool.h>
#include <stdint.h>
#include "surgisim/supervisor/safety_engine.h"
#include "surgisim/telemetry/telemetry.h"
#include "surgisim/status/status_codes.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Legitimate centralized protocol invariants */
#define SURGISIM_IPC_MAGIC          0x53525431U /* "SRT1" */
#define SURGISIM_IPC_PROTO_VERSION  2U          /* Incremented in Phase 5-8 */
#define SURGISIM_IPC_MAX_TEXT       64U
#define SURGISIM_IPC_MAX_EVT_BATCH  4U

typedef enum {
    SURGISIM_MSG_PING                     = 1,
    SURGISIM_MSG_PONG                     = 2,
    SURGISIM_MSG_HEALTH_REQUEST           = 3,
    SURGISIM_MSG_HEALTH_RESPONSE          = 4,
    SURGISIM_MSG_SHUTDOWN_REQUEST         = 5,
    SURGISIM_MSG_ERROR_RESPONSE           = 6,
    SURGISIM_MSG_ACTION_PROPOSAL          = 7,
    SURGISIM_MSG_SAFETY_DECISION          = 8,
    SURGISIM_MSG_HEARTBEAT                = 9,
    SURGISIM_MSG_HEARTBEAT_ACK            = 10,
    SURGISIM_MSG_METRICS_REQUEST          = 11,
    SURGISIM_MSG_METRICS_RESPONSE         = 12,
    SURGISIM_MSG_EVENTS_REQUEST           = 13,
    SURGISIM_MSG_EVENTS_RESPONSE          = 14,
    SURGISIM_MSG_WATCHDOG_STATUS_REQUEST  = 15,
    SURGISIM_MSG_WATCHDOG_STATUS_RESPONSE = 16,
    SURGISIM_MSG_FAULT_INHIBIT            = 17
} surgisim_msg_type_t;

typedef enum {
    SURGISIM_STATE_INIT     = 0,
    SURGISIM_STATE_READY    = 1,
    SURGISIM_STATE_DEGRADED = 2,
    SURGISIM_STATE_STOPPING = 3,
    SURGISIM_STATE_FAULTED  = 4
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
    char policy_sha256[SURGISIM_SHA256_HEX_LEN];
    uint32_t proc_state;
    uint32_t ready;
    uint32_t rt_active;
    uint32_t fault_inhibited;
    uint64_t uptime_ns;
    uint64_t requests_handled;
} surgisim_ipc_health_resp_t;

typedef struct {
    surgisim_ipc_header_t header;
    int32_t error_code;
    char detail[SURGISIM_IPC_MAX_TEXT];
} surgisim_ipc_error_resp_t;

typedef struct {
    surgisim_ipc_header_t header;
    surgisim_action_proposal_t proposal;
} surgisim_ipc_action_proposal_t;

typedef struct {
    surgisim_ipc_header_t header;
    surgisim_safety_decision_t decision;
    uint32_t supervisor_state;
} surgisim_ipc_safety_decision_t;

typedef struct {
    surgisim_ipc_header_t header;
    char process_name[32];
    uint64_t hb_seq;
    uint64_t timestamp_ns;
    uint32_t proc_state;
    char policy_version[32];
    char policy_sha256[SURGISIM_SHA256_HEX_LEN];
} surgisim_ipc_heartbeat_t;

typedef struct {
    surgisim_ipc_header_t header;
    uint32_t accepted;
    uint32_t watchdog_state;
    uint32_t fault_inhibit;
} surgisim_ipc_heartbeat_ack_t;

typedef struct {
    surgisim_ipc_header_t header;
    char requester_name[32];
} surgisim_ipc_metrics_req_t;

typedef struct {
    surgisim_ipc_header_t header;
    surgisim_metrics_snapshot_t metrics;
} surgisim_ipc_metrics_resp_t;

typedef struct {
    surgisim_ipc_header_t header;
    uint64_t min_seq;
    uint32_t max_count;
} surgisim_ipc_events_req_t;

typedef struct {
    surgisim_ipc_header_t header;
    uint32_t count;
    surgisim_event_t events[SURGISIM_IPC_MAX_EVT_BATCH];
} surgisim_ipc_events_resp_t;

typedef struct {
    surgisim_ipc_header_t header;
    uint32_t watchdog_state;
    uint32_t supervisor_healthy;
    uint32_t gateway_healthy;
    uint64_t trips_count;
    uint64_t latched_count;
    char fault_reason[64];
} surgisim_ipc_wd_status_resp_t;

typedef struct {
    surgisim_ipc_header_t header;
    char sender_name[32];
    uint32_t inhibit;
    char reason_code[48];
} surgisim_ipc_fault_inhibit_t;

typedef union {
    surgisim_ipc_header_t          header;
    surgisim_ipc_ping_t            ping;
    surgisim_ipc_pong_t            pong;
    surgisim_ipc_health_req_t      health_req;
    surgisim_ipc_health_resp_t     health_resp;
    surgisim_ipc_error_resp_t      error_resp;
    surgisim_ipc_action_proposal_t action_proposal;
    surgisim_ipc_safety_decision_t safety_decision;
    surgisim_ipc_heartbeat_t       heartbeat;
    surgisim_ipc_heartbeat_ack_t   heartbeat_ack;
    surgisim_ipc_metrics_req_t     metrics_req;
    surgisim_ipc_metrics_resp_t    metrics_resp;
    surgisim_ipc_events_req_t      events_req;
    surgisim_ipc_events_resp_t     events_resp;
    surgisim_ipc_wd_status_resp_t  wd_status_resp;
    surgisim_ipc_fault_inhibit_t   fault_inhibit;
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
