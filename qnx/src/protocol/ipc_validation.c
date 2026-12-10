#include "surgisim/protocol/ipc_messages.h"
#include <string.h>

static uint32_t expected_payload_size(surgisim_msg_type_t type) {
    switch (type) {
        case SURGISIM_MSG_PING:
            return (uint32_t)(sizeof(surgisim_ipc_ping_t) - sizeof(surgisim_ipc_header_t));
        case SURGISIM_MSG_PONG:
            return (uint32_t)(sizeof(surgisim_ipc_pong_t) - sizeof(surgisim_ipc_header_t));
        case SURGISIM_MSG_HEALTH_REQUEST:
            return (uint32_t)(sizeof(surgisim_ipc_health_req_t) - sizeof(surgisim_ipc_header_t));
        case SURGISIM_MSG_HEALTH_RESPONSE:
            return (uint32_t)(sizeof(surgisim_ipc_health_resp_t) - sizeof(surgisim_ipc_header_t));
        case SURGISIM_MSG_SHUTDOWN_REQUEST:
        case SURGISIM_MSG_WATCHDOG_STATUS_REQUEST:
            return 0U;
        case SURGISIM_MSG_ERROR_RESPONSE:
            return (uint32_t)(sizeof(surgisim_ipc_error_resp_t) - sizeof(surgisim_ipc_header_t));
        case SURGISIM_MSG_ACTION_PROPOSAL:
            return (uint32_t)(sizeof(surgisim_ipc_action_proposal_t) - sizeof(surgisim_ipc_header_t));
        case SURGISIM_MSG_SAFETY_DECISION:
            return (uint32_t)(sizeof(surgisim_ipc_safety_decision_t) - sizeof(surgisim_ipc_header_t));
        case SURGISIM_MSG_HEARTBEAT:
            return (uint32_t)(sizeof(surgisim_ipc_heartbeat_t) - sizeof(surgisim_ipc_header_t));
        case SURGISIM_MSG_HEARTBEAT_ACK:
            return (uint32_t)(sizeof(surgisim_ipc_heartbeat_ack_t) - sizeof(surgisim_ipc_header_t));
        case SURGISIM_MSG_METRICS_REQUEST:
            return (uint32_t)(sizeof(surgisim_ipc_metrics_req_t) - sizeof(surgisim_ipc_header_t));
        case SURGISIM_MSG_METRICS_RESPONSE:
            return (uint32_t)(sizeof(surgisim_ipc_metrics_resp_t) - sizeof(surgisim_ipc_header_t));
        case SURGISIM_MSG_EVENTS_REQUEST:
            return (uint32_t)(sizeof(surgisim_ipc_events_req_t) - sizeof(surgisim_ipc_header_t));
        case SURGISIM_MSG_EVENTS_RESPONSE:
            return (uint32_t)(sizeof(surgisim_ipc_events_resp_t) - sizeof(surgisim_ipc_header_t));
        case SURGISIM_MSG_WATCHDOG_STATUS_RESPONSE:
            return (uint32_t)(sizeof(surgisim_ipc_wd_status_resp_t) - sizeof(surgisim_ipc_header_t));
        case SURGISIM_MSG_FAULT_INHIBIT:
            return (uint32_t)(sizeof(surgisim_ipc_fault_inhibit_t) - sizeof(surgisim_ipc_header_t));
        default:
            return UINT32_MAX;
    }
}

surgisim_status_t surgisim_ipc_init_header(
    surgisim_ipc_header_t *hdr,
    surgisim_msg_type_t type,
    uint32_t payload_len,
    uint32_t sequence_num,
    uint64_t correlation_id
) {
    if (hdr == NULL || correlation_id == 0ULL) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    memset(hdr, 0, sizeof(*hdr));
    hdr->magic = SURGISIM_IPC_MAGIC;
    hdr->protocol_version = SURGISIM_IPC_PROTO_VERSION;
    hdr->msg_type = (uint16_t)type;
    hdr->payload_len = payload_len;
    hdr->sequence_num = sequence_num;
    hdr->correlation_id = correlation_id;
    hdr->reserved = 0U;
    return SURGISIM_OK;
}

surgisim_status_t surgisim_ipc_validate_header(
    const surgisim_ipc_header_t *hdr,
    uint32_t max_message_bytes,
    uint32_t expected_min_payload
) {
    uint32_t expected_exact;

    if (hdr == NULL || max_message_bytes < sizeof(surgisim_ipc_header_t)) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    if (hdr->magic != SURGISIM_IPC_MAGIC) {
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }
    if (hdr->protocol_version != SURGISIM_IPC_PROTO_VERSION) {
        return SURGISIM_ERR_PROTOCOL_VERSION;
    }
    if (hdr->reserved != 0U || hdr->correlation_id == 0ULL) {
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }
    expected_exact = expected_payload_size((surgisim_msg_type_t)hdr->msg_type);
    if (expected_exact == UINT32_MAX) {
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }
    if (hdr->payload_len != expected_exact || hdr->payload_len < expected_min_payload) {
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }
    if ((uint64_t)sizeof(surgisim_ipc_header_t) + (uint64_t)hdr->payload_len > (uint64_t)max_message_bytes) {
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }
    return SURGISIM_OK;
}

surgisim_status_t surgisim_ipc_validate_envelope(
    const surgisim_ipc_envelope_t *env,
    uint32_t received_bytes,
    uint32_t max_message_bytes
) {
    surgisim_status_t st;

    if (env == NULL || received_bytes < sizeof(surgisim_ipc_header_t)) {
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }
    st = surgisim_ipc_validate_header(&env->header, max_message_bytes, 0U);
    if (st != SURGISIM_OK) {
        return st;
    }
    if (received_bytes != (uint32_t)sizeof(surgisim_ipc_header_t) + env->header.payload_len) {
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }
    return SURGISIM_OK;
}
