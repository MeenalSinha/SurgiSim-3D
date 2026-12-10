#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "test_harness.h"
#include "surgisim/ipc/qnx_ipc.h"
#include "surgisim/protocol/ipc_messages.h"

/*
 * Native QNX IPC integration test (requires QNX 8.0 runtime & running qnx_supervisor).
 * On non-QNX hosts, verifies honest SURGISIM_ERR_NOT_READY stub behavior and exits
 * with SURGISIM_TEST_SKIP_CODE (77) so test runners mark it SKIPPED, never PASSED.
 */
int main(int argc, char **argv) {
#ifdef __QNX__
    const char *svc = (argc > 1) ? argv[1] : "surgisim/supervisor";
    surgisim_ipc_client_t cli;
    surgisim_ipc_envelope_t req, resp;
    surgisim_status_t st;
    uint32_t plen;

    st = surgisim_ipc_client_connect(&cli, svc);
    TEST_ASSERT(st == SURGISIM_OK);

    memset(&req, 0, sizeof(req));
    plen = (uint32_t)(sizeof(surgisim_ipc_health_req_t) - sizeof(surgisim_ipc_header_t));
    TEST_ASSERT(surgisim_ipc_init_header(&req.header, SURGISIM_MSG_HEALTH_REQUEST, plen, 1U, 777ULL) == SURGISIM_OK);
    snprintf(req.health_req.requester_name, sizeof(req.health_req.requester_name), "%s", "test_qnx_ipc");

    st = surgisim_ipc_client_send_recv(&cli, &req, sizeof(surgisim_ipc_health_req_t), &resp, 4096U, 500U);
    TEST_ASSERT(st == SURGISIM_OK);
    TEST_ASSERT(resp.header.msg_type == SURGISIM_MSG_HEALTH_RESPONSE);
    TEST_ASSERT(resp.health_resp.ready == 1U);

    surgisim_ipc_client_close(&cli);
    printf("test_qnx_ipc: QNX NATIVE IPC ROUND-TRIP PASSED.\n");
    return EXIT_SUCCESS;
#else
    surgisim_ipc_client_t cli;
    (void)argc; (void)argv;
    TEST_ASSERT(surgisim_ipc_client_connect(&cli, "surgisim/supervisor") == SURGISIM_ERR_NOT_READY);
    printf("test_qnx_ipc: SKIPPED (non-QNX host; honest NOT_READY stub verified).\n");
    return SURGISIM_TEST_SKIP_CODE;
#endif
}
