#ifndef SURGISIM_GATEWAY_TCP_BRIDGE_H
#define SURGISIM_GATEWAY_TCP_BRIDGE_H

#include <stdint.h>
#include <stddef.h>
#include "surgisim/protocol/ipc_messages.h"
#include "surgisim/status/status_codes.h"

#ifdef __cplusplus
extern "C" {
#endif

#define SURGISIM_SRT1_HEADER_BYTES 12U
#define SURGISIM_SRT1_PROTO_VER    1U
#define SURGISIM_SRT1_HMAC_BYTES   32U

typedef enum {
    SURGISIM_TCP_ACTION_PROPOSAL = 1,
    SURGISIM_TCP_SAFETY_DECISION = 2,
    SURGISIM_TCP_HEALTH_REQ      = 3,
    SURGISIM_TCP_HEALTH_RESP     = 4
} surgisim_tcp_msg_type_t;

surgisim_status_t surgisim_srt1_decode_header(
    const uint8_t header[SURGISIM_SRT1_HEADER_BYTES],
    uint32_t max_payload_bytes,
    uint16_t *out_msg_type,
    uint32_t *out_payload_len
);

surgisim_status_t surgisim_srt1_translate_request_to_ipc(
    const uint8_t *frame_bytes,
    size_t frame_len,
    const uint8_t *hmac_key,
    size_t hmac_key_len,
    uint32_t max_payload_bytes,
    surgisim_ipc_envelope_t *out_ipc_req,
    uint32_t *out_ipc_size,
    char *out_req_id,
    uint32_t out_req_id_size
);

surgisim_status_t surgisim_srt1_encode_ipc_response(
    const surgisim_ipc_envelope_t *ipc_resp,
    const char *req_id,
    uint32_t sequence_num,
    uint64_t deadline_ns,
    const uint8_t *hmac_key,
    size_t hmac_key_len,
    uint32_t max_payload_bytes,
    uint8_t *out_frame,
    size_t out_frame_cap,
    size_t *out_frame_len
);

#ifdef __cplusplus
}
#endif

#endif /* SURGISIM_GATEWAY_TCP_BRIDGE_H */
