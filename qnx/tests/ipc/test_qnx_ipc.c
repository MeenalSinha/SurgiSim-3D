#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include "surgisim/ipc/qnx_ipc.h"
#include "surgisim/protocol/ipc_messages.h"

/*
 * Native QNX IPC integration test (requires QNX 8.0 runtime & running qnx_supervisor).
 * Compiled with qcc via qnx/Makefile target test_qnx_ipc.
 */
int main(int argc, char **argv) {
#ifdef __QNX__
    const char *svc = (argc > 1) ? argv[1] : "surgisim/supervisor";
    surgisim_ipc_client_t cli;
    surgisim_ipc_envelope_t req, resp;
    surgisim_status_t st;

    st = surgisim_ipc_client_connect(&cli, svc);
    assert(st == SURGISIM_OK);

    memset(&req, 0, sizeof(req));
    uint32_t plen = (uint32_t)(sizeof(surgisim_ipc_health_req_t) - sizeof(surgisim_ipc_header_t));
    assert(surgisim_ipc_init_header(&req.header, SURGISIM_MSG_HEALTH_REQUEST, plen, 1U, 777ULL) == SURGISIM_OK);
    snprintf(req.health_req.requester_name, sizeof(req.health_req.requester_name), "%s", "test_qnx_ipc");

    st = surgisim_ipc_client_send_recv(&cli, &req, sizeof(surgisim_ipc_health_req_t), &resp, 4096U, 500U);
    assert(st == SURGISIM_OK);
    assert(resp.header.msg_type == SURGISIM_MSG_HEALTH_RESPONSE);
    assert(resp.health_resp.ready == 1U);

    surgisim_ipc_client_close(&cli);
    printf("test_qnx_ipc: QNX NATIVE IPC ROUND-TRIP PASSED.\n");
    return EXIT_SUCCESS;
#else
    (void)argc; (void)argv;
    printf("test_qnx_ipc: SKIPPED (not running on QNX 8.0 target).\n");
    return EXIT_SUCCESS;
#endif
}
