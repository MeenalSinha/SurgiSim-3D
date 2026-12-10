#include "surgisim/gateway/tcp_bridge.h"
#include "surgisim/config/json_min.h"
#include "surgisim/crypto/hmac_sha256.h"
#include <ctype.h>
#include <errno.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uint16_t read_be16(const uint8_t *p) {
    return (uint16_t)(((uint16_t)p[0] << 8) | (uint16_t)p[1]);
}

static uint32_t read_be32(const uint8_t *p) {
    return ((uint32_t)p[0] << 24) | ((uint32_t)p[1] << 16) |
           ((uint32_t)p[2] << 8) | (uint32_t)p[3];
}

static void write_be16(uint8_t *p, uint16_t v) {
    p[0] = (uint8_t)((v >> 8) & 0xFFU);
    p[1] = (uint8_t)(v & 0xFFU);
}

static void write_be32(uint8_t *p, uint32_t v) {
    p[0] = (uint8_t)((v >> 24) & 0xFFU);
    p[1] = (uint8_t)((v >> 16) & 0xFFU);
    p[2] = (uint8_t)((v >> 8) & 0xFFU);
    p[3] = (uint8_t)(v & 0xFFU);
}

static bool extract_double_token(const char *json, const char *key, double *out_val) {
    char pat[64];
    const char *p;
    char *endp = NULL;
    double val;

    if (json == NULL || key == NULL || out_val == NULL) {
        return false;
    }
    snprintf(pat, sizeof(pat), "\"%s\"", key);
    p = strstr(json, pat);
    if (p == NULL) {
        return false;
    }
    p += strlen(pat);
    while (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n') {
        p++;
    }
    if (*p != ':') {
        return false;
    }
    p++;
    while (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n') {
        p++;
    }
    if (*p != '-' && !isdigit((unsigned char)*p)) {
        return false;
    }
    errno = 0;
    val = strtod(p, &endp);
    if (endp == p || errno == ERANGE || !isfinite(val)) {
        return false;
    }
    *out_val = val;
    return true;
}

static bool extract_object_slice(const char *json, const char *key, char *out_buf, size_t cap) {
    char pat[64];
    const char *p;
    size_t len = 0U;
    int depth = 0;
    bool in_str = false;

    snprintf(pat, sizeof(pat), "\"%s\"", key);
    p = strstr(json, pat);
    if (p == NULL) {
        return false;
    }
    p += strlen(pat);
    while (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n') p++;
    if (*p != ':') return false;
    p++;
    while (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n') p++;
    if (*p != '{') return false;

    while (*p != '\0' && len + 1U < cap) {
        char c = *p;
        out_buf[len++] = c;
        if (c == '"' && (len < 2U || out_buf[len - 2U] != '\\')) {
            in_str = !in_str;
        } else if (!in_str) {
            if (c == '{') depth++;
            else if (c == '}') {
                depth--;
                if (depth == 0) {
                    out_buf[len] = '\0';
                    return true;
                }
            }
        }
        p++;
    }
    return false;
}

surgisim_status_t surgisim_srt1_decode_header(
    const uint8_t header[SURGISIM_SRT1_HEADER_BYTES],
    uint32_t max_payload_bytes,
    uint16_t *out_msg_type,
    uint32_t *out_payload_len
) {
    uint32_t magic;
    uint16_t ver, mtype;
    uint32_t plen;

    if (header == NULL || out_msg_type == NULL || out_payload_len == NULL || max_payload_bytes == 0U) {
        return SURGISIM_ERR_INVALID_ARG;
    }

    magic = read_be32(header);
    ver = read_be16(header + 4U);
    mtype = read_be16(header + 6U);
    plen = read_be32(header + 8U);

    if (magic != SURGISIM_IPC_MAGIC || ver != SURGISIM_SRT1_PROTO_VER) {
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }
    if (mtype != SURGISIM_TCP_ACTION_PROPOSAL && mtype != SURGISIM_TCP_HEALTH_REQ) {
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }
    if (plen == 0U || plen > max_payload_bytes) {
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }

    *out_msg_type = mtype;
    *out_payload_len = plen;
    return SURGISIM_OK;
}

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
) {
    uint16_t mtype = 0U;
    uint32_t plen = 0U;
    surgisim_status_t st;
    char json_buf[4096];
    char pos_buf[512];
    uint64_t seq64 = 0ULL;
    uint64_t proto_ver = 0ULL;
    uint32_t ipc_plen = 0U;

    if (frame_bytes == NULL || out_ipc_req == NULL || out_ipc_size == NULL ||
        out_req_id == NULL || out_req_id_size < 32U ||
        frame_len < SURGISIM_SRT1_HEADER_BYTES + SURGISIM_SRT1_HMAC_BYTES) {
        return SURGISIM_ERR_INVALID_ARG;
    }

    st = surgisim_srt1_decode_header(frame_bytes, max_payload_bytes, &mtype, &plen);
    if (st != SURGISIM_OK) {
        return st;
    }
    if (frame_len != (size_t)SURGISIM_SRT1_HEADER_BYTES + (size_t)plen + SURGISIM_SRT1_HMAC_BYTES ||
        plen >= sizeof(json_buf)) {
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }

    if (!surgisim_hmac_sha256_verify(
            hmac_key,
            hmac_key_len,
            frame_bytes,
            (size_t)SURGISIM_SRT1_HEADER_BYTES + (size_t)plen,
            frame_bytes + SURGISIM_SRT1_HEADER_BYTES + plen)) {
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }

    memcpy(json_buf, frame_bytes + SURGISIM_SRT1_HEADER_BYTES, plen);
    json_buf[plen] = '\0';
    if (strlen(json_buf) != plen) {
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }

    memset(out_ipc_req, 0, sizeof(*out_ipc_req));
    if (surgisim_json_get_string(json_buf, "request_id", out_req_id, out_req_id_size) != SURGISIM_OK) {
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }

    if (mtype == SURGISIM_TCP_HEALTH_REQ) {
        ipc_plen = (uint32_t)(sizeof(surgisim_ipc_health_req_t) - sizeof(surgisim_ipc_header_t));
        st = surgisim_ipc_init_header(&out_ipc_req->header, SURGISIM_MSG_HEALTH_REQUEST, ipc_plen, 1U, 1ULL);
        if (st != SURGISIM_OK) return st;
        snprintf(out_ipc_req->health_req.requester_name, sizeof(out_ipc_req->health_req.requester_name), "%s", "qnx_gateway");
        *out_ipc_size = (uint32_t)sizeof(surgisim_ipc_health_req_t);
        return SURGISIM_OK;
    }

    if (surgisim_json_get_uint64(json_buf, "protocol_version", &proto_ver) != SURGISIM_OK || proto_ver != 1ULL) {
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }
    if (surgisim_json_get_uint64(json_buf, "sequence_num", &seq64) != SURGISIM_OK || seq64 == 0ULL || seq64 > UINT32_MAX) {
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }
    if (surgisim_json_get_string(json_buf, "organ", out_ipc_req->action_proposal.proposal.organ_id, sizeof(out_ipc_req->action_proposal.proposal.organ_id)) != SURGISIM_OK ||
        surgisim_json_get_string(json_buf, "action_type", out_ipc_req->action_proposal.proposal.action_type, sizeof(out_ipc_req->action_proposal.proposal.action_type)) != SURGISIM_OK ||
        surgisim_json_get_string(json_buf, "coordinate_frame", out_ipc_req->action_proposal.proposal.coordinate_frame, sizeof(out_ipc_req->action_proposal.proposal.coordinate_frame)) != SURGISIM_OK ||
        surgisim_json_get_string(json_buf, "policy_version", out_ipc_req->action_proposal.proposal.policy_version, sizeof(out_ipc_req->action_proposal.proposal.policy_version)) != SURGISIM_OK) {
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }
    if (!extract_object_slice(json_buf, "position", pos_buf, sizeof(pos_buf)) ||
        !extract_double_token(pos_buf, "x", &out_ipc_req->action_proposal.proposal.x) ||
        !extract_double_token(pos_buf, "y", &out_ipc_req->action_proposal.proposal.y) ||
        !extract_double_token(pos_buf, "z", &out_ipc_req->action_proposal.proposal.z) ||
        !extract_double_token(json_buf, "patient_baseline_risk", &out_ipc_req->action_proposal.proposal.patient_baseline_risk)) {
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }
    (void)surgisim_json_get_string(json_buf, "policy_sha256", out_ipc_req->action_proposal.proposal.policy_sha256, sizeof(out_ipc_req->action_proposal.proposal.policy_sha256));
    snprintf(out_ipc_req->action_proposal.proposal.request_id, sizeof(out_ipc_req->action_proposal.proposal.request_id), "%s", out_req_id);

    ipc_plen = (uint32_t)(sizeof(surgisim_ipc_action_proposal_t) - sizeof(surgisim_ipc_header_t));
    st = surgisim_ipc_init_header(&out_ipc_req->header, SURGISIM_MSG_ACTION_PROPOSAL, ipc_plen, (uint32_t)seq64, seq64);
    if (st != SURGISIM_OK) {
        return st;
    }
    *out_ipc_size = (uint32_t)sizeof(surgisim_ipc_action_proposal_t);
    return SURGISIM_OK;
}

static const char *outcome_str(surgisim_safety_outcome_t o) {
    switch (o) {
        case SURGISIM_DECISION_ALLOW: return "ALLOW";
        case SURGISIM_DECISION_FLAG:  return "FLAG";
        default:                      return "BLOCK";
    }
}

static const char *proc_health_str(uint32_t st, uint32_t fault_inhibited) {
    if (fault_inhibited != 0U || st == SURGISIM_STATE_FAULTED) return "FAULT_LATCHED";
    if (st == SURGISIM_STATE_READY) return "HEALTHY";
    if (st == SURGISIM_STATE_DEGRADED) return "DEGRADED";
    if (st == SURGISIM_STATE_INIT) return "INITIALIZING";
    return "UNKNOWN";
}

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
) {
    char json_buf[2048];
    int n = 0;
    uint16_t tcp_type = 0U;
    uint32_t plen;
    uint8_t mac[SURGISIM_SRT1_HMAC_BYTES];
    surgisim_status_t st;

    if (ipc_resp == NULL || req_id == NULL || out_frame == NULL || out_frame_len == NULL) {
        return SURGISIM_ERR_INVALID_ARG;
    }

    if (ipc_resp->header.msg_type == SURGISIM_MSG_SAFETY_DECISION) {
        const surgisim_safety_decision_t *d = &ipc_resp->safety_decision.decision;
        const char *rule0 = (d->triggered_count > 0U && d->triggered_rule_ids[0][0] != '\0')
                                ? d->triggered_rule_ids[0]
                                : "QNX-DEFAULT";
        const char *reason0 = (d->primary_reason_code[0] != '\0') ? d->primary_reason_code : "NONE";
        tcp_type = SURGISIM_TCP_SAFETY_DECISION;
        n = snprintf(
            json_buf,
            sizeof(json_buf),
            "{\"protocol_version\":1,\"request_id\":\"%s\",\"sequence_num\":%u,"
            "\"decision_status\":\"%s\",\"applicable_rule_ids\":[\"%s\"],"
            "\"reason_codes\":[\"%s\"],\"processing_duration_ns\":%llu,"
            "\"deadline_ns\":%llu,\"deadline_met\":%s,\"supervisor_health\":\"HEALTHY\","
            "\"policy_version\":\"%s\",\"policy_sha256\":\"%s\"}",
            req_id,
            sequence_num,
            outcome_str(d->outcome),
            rule0,
            reason0,
            (unsigned long long)d->eval_duration_ns,
            (unsigned long long)deadline_ns,
            d->deadline_met ? "true" : "false",
            d->policy_version,
            d->policy_sha256
        );
    } else if (ipc_resp->header.msg_type == SURGISIM_MSG_HEALTH_RESPONSE) {
        const surgisim_ipc_health_resp_t *h = &ipc_resp->health_resp;
        tcp_type = SURGISIM_TCP_HEALTH_RESP;
        n = snprintf(
            json_buf,
            sizeof(json_buf),
            "{\"protocol_version\":1,\"request_id\":\"%s\","
            "\"supervisor_health\":\"%s\",\"gateway_health\":\"HEALTHY\",\"monitor_health\":\"HEALTHY\","
            "\"policy_version\":\"%s\",\"policy_sha256\":\"%s\",\"uptime_ms\":%llu}",
            req_id,
            proc_health_str(h->proc_state, h->fault_inhibited),
            h->policy_version,
            h->policy_sha256,
            (unsigned long long)(h->uptime_ns / 1000000ULL)
        );
    } else {
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }

    if (n <= 0 || (size_t)n >= sizeof(json_buf)) {
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }
    plen = (uint32_t)n;
    if (plen > max_payload_bytes ||
        out_frame_cap < (size_t)SURGISIM_SRT1_HEADER_BYTES + (size_t)plen + SURGISIM_SRT1_HMAC_BYTES) {
        return SURGISIM_ERR_INVALID_ARG;
    }

    write_be32(out_frame, SURGISIM_IPC_MAGIC);
    write_be16(out_frame + 4U, SURGISIM_SRT1_PROTO_VER);
    write_be16(out_frame + 6U, tcp_type);
    write_be32(out_frame + 8U, plen);
    memcpy(out_frame + SURGISIM_SRT1_HEADER_BYTES, json_buf, plen);

    st = surgisim_hmac_sha256(
        hmac_key, hmac_key_len, out_frame, (size_t)SURGISIM_SRT1_HEADER_BYTES + (size_t)plen, mac
    );
    if (st != SURGISIM_OK) {
        return st;
    }
    memcpy(out_frame + SURGISIM_SRT1_HEADER_BYTES + plen, mac, SURGISIM_SRT1_HMAC_BYTES);
    *out_frame_len = (size_t)SURGISIM_SRT1_HEADER_BYTES + (size_t)plen + SURGISIM_SRT1_HMAC_BYTES;
    return SURGISIM_OK;
}
