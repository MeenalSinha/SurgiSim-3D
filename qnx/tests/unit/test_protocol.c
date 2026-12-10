#include <stdio.h>
#include <string.h>
#include "test_harness.h"
#include "surgisim/protocol/ipc_messages.h"

static void test_valid_messages(void) {
    surgisim_ipc_envelope_t env;
    uint32_t plen;

    memset(&env, 0, sizeof(env));
    plen = (uint32_t)(sizeof(surgisim_ipc_ping_t) - sizeof(surgisim_ipc_header_t));
    TEST_ASSERT(surgisim_ipc_init_header(&env.header, SURGISIM_MSG_PING, plen, 1U, 42ULL) == SURGISIM_OK);
    TEST_ASSERT(surgisim_ipc_validate_envelope(&env, sizeof(surgisim_ipc_ping_t), 4096U) == SURGISIM_OK);

    memset(&env, 0, sizeof(env));
    plen = (uint32_t)(sizeof(surgisim_ipc_health_resp_t) - sizeof(surgisim_ipc_header_t));
    TEST_ASSERT(surgisim_ipc_init_header(&env.header, SURGISIM_MSG_HEALTH_RESPONSE, plen, 2U, 99ULL) == SURGISIM_OK);
    TEST_ASSERT(surgisim_ipc_validate_envelope(&env, sizeof(surgisim_ipc_health_resp_t), 4096U) == SURGISIM_OK);

    memset(&env, 0, sizeof(env));
    plen = (uint32_t)(sizeof(surgisim_ipc_fault_inhibit_t) - sizeof(surgisim_ipc_header_t));
    TEST_ASSERT(surgisim_ipc_init_header(&env.header, SURGISIM_MSG_FAULT_INHIBIT, plen, 3U, 100ULL) == SURGISIM_OK);
    TEST_ASSERT(surgisim_ipc_validate_envelope(&env, sizeof(surgisim_ipc_fault_inhibit_t), 4096U) == SURGISIM_OK);
}

static void test_invalid_messages_rejected(void) {
    surgisim_ipc_envelope_t env;
    uint32_t plen = (uint32_t)(sizeof(surgisim_ipc_ping_t) - sizeof(surgisim_ipc_header_t));

    memset(&env, 0, sizeof(env));
    TEST_ASSERT(surgisim_ipc_init_header(&env.header, SURGISIM_MSG_PING, plen, 1U, 42ULL) == SURGISIM_OK);

    /* Bad magic */
    env.header.magic = 0xDEADBEEFU;
    TEST_ASSERT(surgisim_ipc_validate_envelope(&env, sizeof(surgisim_ipc_ping_t), 4096U) == SURGISIM_ERR_PROTOCOL_INVALID);
    env.header.magic = SURGISIM_IPC_MAGIC;

    /* Unsupported version */
    env.header.protocol_version = 99U;
    TEST_ASSERT(surgisim_ipc_validate_envelope(&env, sizeof(surgisim_ipc_ping_t), 4096U) == SURGISIM_ERR_PROTOCOL_VERSION);
    env.header.protocol_version = SURGISIM_IPC_PROTO_VERSION;

    /* Unknown message type */
    env.header.msg_type = 999U;
    TEST_ASSERT(surgisim_ipc_validate_envelope(&env, sizeof(surgisim_ipc_ping_t), 4096U) == SURGISIM_ERR_PROTOCOL_INVALID);
    env.header.msg_type = SURGISIM_MSG_PING;

    /* Non-zero reserved field */
    env.header.reserved = 1U;
    TEST_ASSERT(surgisim_ipc_validate_envelope(&env, sizeof(surgisim_ipc_ping_t), 4096U) == SURGISIM_ERR_PROTOCOL_INVALID);
    env.header.reserved = 0U;

    /* Truncated receive length */
    TEST_ASSERT(surgisim_ipc_validate_envelope(&env, sizeof(surgisim_ipc_ping_t) - 4U, 4096U) == SURGISIM_ERR_PROTOCOL_INVALID);

    /* Exceeds max_message_bytes */
    TEST_ASSERT(surgisim_ipc_validate_envelope(&env, sizeof(surgisim_ipc_ping_t), 32U) == SURGISIM_ERR_PROTOCOL_INVALID);

    /* Zero correlation_id rejected */
    TEST_ASSERT(surgisim_ipc_init_header(&env.header, SURGISIM_MSG_PING, plen, 1U, 0ULL) == SURGISIM_ERR_INVALID_ARG);
}

int main(void) {
    test_valid_messages();
    test_invalid_messages_rejected();
    printf("test_protocol: ALL TESTS PASSED (2 suites).\n");
    return 0;
}
