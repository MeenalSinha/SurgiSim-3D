#include "test_harness.h"
#include "surgisim/crypto/hmac_sha256.h"
#include "surgisim/gateway/tcp_bridge.h"
#include <math.h>
#include <stdio.h>
#include <string.h>

static void write_be16_t(uint8_t *p, uint16_t v) {
    p[0] = (uint8_t)((v >> 8) & 0xFFU);
    p[1] = (uint8_t)(v & 0xFFU);
}

static void write_be32_t(uint8_t *p, uint32_t v) {
    p[0] = (uint8_t)((v >> 24) & 0xFFU);
    p[1] = (uint8_t)((v >> 16) & 0xFFU);
    p[2] = (uint8_t)((v >> 8) & 0xFFU);
    p[3] = (uint8_t)(v & 0xFFU);
}

static void test_hmac_sha256_cross_language_vector(void) {
    const char *key_str = "0123456789abcdef0123456789abcdef";
    const uint8_t *key = (const uint8_t *)key_str;
    const size_t key_len = 32U;
    /* Exact SRT1 HEALTH_REQ frame header + {"ping":1} matching Python test_phase9 vector */
    const char *payload = "{\"ping\":1}";
    uint8_t frame[12 + 10 + 32];
    uint8_t mac[32];
    uint32_t plen = (uint32_t)strlen(payload);

    write_be32_t(frame, SURGISIM_IPC_MAGIC);
    write_be16_t(frame + 4, 1U);
    write_be16_t(frame + 6, SURGISIM_TCP_HEALTH_REQ);
    write_be32_t(frame + 8, plen);
    memcpy(frame + 12, payload, plen);

    TEST_ASSERT(surgisim_hmac_sha256(key, key_len, frame, 12U + plen, mac) == SURGISIM_OK);
    memcpy(frame + 12U + plen, mac, 32U);
    TEST_ASSERT(surgisim_hmac_sha256_verify(key, key_len, frame, 12U + plen, mac) == true);

    /* Tamper check */
    mac[0] ^= 0xFFU;
    TEST_ASSERT(surgisim_hmac_sha256_verify(key, key_len, frame, 12U + plen, mac) == false);

    /* Weak key rejected */
    TEST_ASSERT(surgisim_hmac_sha256(key, 10U, frame, 12U + plen, mac) == SURGISIM_ERR_CONFIG_INVALID);
}

static void test_srt1_action_proposal_and_response_translation(void) {
    const char *key_str = "0123456789abcdef0123456789abcdef";
    const uint8_t *key = (const uint8_t *)key_str;
    const size_t key_len = 32U;
    const char *json =
        "{\"protocol_version\":1,\"request_id\":\"REQ-C9\",\"sequence_num\":7,"
        "\"session_id\":\"S1\",\"action_id\":\"ACT-0007\",\"organ\":\"liver\","
        "\"action_type\":\"incision\",\"position\":{\"x\":0.1,\"y\":0.2,\"z\":0.0},"
        "\"coordinate_frame\":\"organ_local_cartesian\",\"anatomy_version\":\"1.0.0\","
        "\"policy_version\":\"1.0.0\",\"patient_baseline_risk\":0.15,"
        "\"request_timestamp_utc\":\"2026-12-10T10:00:00Z\"}";
    uint32_t plen = (uint32_t)strlen(json);
    uint8_t frame[12 + 512 + 32];
    uint8_t mac[32];
    surgisim_ipc_envelope_t ipc_req, ipc_resp;
    uint32_t ipc_size = 0U;
    char req_id[64];
    uint8_t out_frame[2048];
    size_t out_len = 0U;
    uint16_t dec_type = 0U;
    uint32_t dec_len = 0U;

    write_be32_t(frame, SURGISIM_IPC_MAGIC);
    write_be16_t(frame + 4, 1U);
    write_be16_t(frame + 6, SURGISIM_TCP_ACTION_PROPOSAL);
    write_be32_t(frame + 8, plen);
    memcpy(frame + 12, json, plen);
    TEST_ASSERT(surgisim_hmac_sha256(key, key_len, frame, 12U + plen, mac) == SURGISIM_OK);
    memcpy(frame + 12U + plen, mac, 32U);

    TEST_ASSERT(surgisim_srt1_translate_request_to_ipc(
        frame, 12U + plen + 32U, key, key_len, 4096U,
        &ipc_req, &ipc_size, req_id, sizeof(req_id)) == SURGISIM_OK);
    TEST_ASSERT(strcmp(req_id, "REQ-C9") == 0);
    TEST_ASSERT(ipc_req.header.msg_type == SURGISIM_MSG_ACTION_PROPOSAL);
    TEST_ASSERT(ipc_req.header.sequence_num == 7U);
    TEST_ASSERT(strcmp(ipc_req.action_proposal.proposal.organ_id, "liver") == 0);
    TEST_ASSERT(fabs(ipc_req.action_proposal.proposal.x - 0.1) < 1e-6);

    /* Tamper frame byte -> rejected */
    frame[14] ^= 0x01U;
    TEST_ASSERT(surgisim_srt1_translate_request_to_ipc(
        frame, 12U + plen + 32U, key, key_len, 4096U,
        &ipc_req, &ipc_size, req_id, sizeof(req_id)) == SURGISIM_ERR_PROTOCOL_INVALID);

    /* Invalid magic -> rejected before payload allocation */
    write_be32_t(frame, 0xDEADBEEFU);
    TEST_ASSERT(surgisim_srt1_decode_header(frame, 4096U, &dec_type, &dec_len) == SURGISIM_ERR_PROTOCOL_INVALID);

    /* Encode SURGISIM_MSG_SAFETY_DECISION -> SRT1 frame */
    memset(&ipc_resp, 0, sizeof(ipc_resp));
    ipc_resp.header.msg_type = SURGISIM_MSG_SAFETY_DECISION;
    ipc_resp.safety_decision.decision.outcome = SURGISIM_DECISION_BLOCK;
    ipc_resp.safety_decision.decision.triggered_count = 1U;
    snprintf(ipc_resp.safety_decision.decision.triggered_rule_ids[0], 32U, "%s", "QNX-CR-001");
    snprintf(ipc_resp.safety_decision.decision.primary_reason_code, 48U, "%s", "CRITICAL_ZONE_PENETRATION");
    ipc_resp.safety_decision.decision.eval_duration_ns = 15000ULL;
    ipc_resp.safety_decision.decision.deadline_met = true;
    snprintf(ipc_resp.safety_decision.decision.policy_version, 32U, "%s", "1.0.0");
    memset(ipc_resp.safety_decision.decision.policy_sha256, 'a', 64U);
    ipc_resp.safety_decision.decision.policy_sha256[64] = '\0';

    TEST_ASSERT(surgisim_srt1_encode_ipc_response(
        &ipc_resp, "REQ-C9", 7U, 5000000ULL, key, key_len, 4096U,
        out_frame, sizeof(out_frame), &out_len) == SURGISIM_OK);
    TEST_ASSERT(out_len > SURGISIM_SRT1_HEADER_BYTES + SURGISIM_SRT1_HMAC_BYTES);
    TEST_ASSERT(surgisim_hmac_sha256_verify(
        key, key_len, out_frame, out_len - SURGISIM_SRT1_HMAC_BYTES,
        out_frame + out_len - SURGISIM_SRT1_HMAC_BYTES) == true);
}

int main(void) {
    test_hmac_sha256_cross_language_vector();
    test_srt1_action_proposal_and_response_translation();
    printf("test_gateway_bridge: ALL TESTS PASSED (2 suites).\n");
    return 0;
}
