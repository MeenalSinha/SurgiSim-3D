#define _POSIX_C_SOURCE 200809L
#include "surgisim/common/lifecycle.h"
#include <signal.h>
#include <stddef.h>

static volatile sig_atomic_t g_shutdown_signal = 0;

static void surgisim_signal_handler(int signum) {
    (void)signum;
    g_shutdown_signal = 1;
}

surgisim_status_t surgisim_lifecycle_init(
    surgisim_lifecycle_t *lc,
    surgisim_process_role_t role,
    const char *process_name
) {
    if (lc == NULL || process_name == NULL || process_name[0] == '\0') {
        return SURGISIM_ERR_INVALID_ARG;
    }
    lc->role = role;
    lc->process_name = process_name;
    lc->shutdown_requested = false;
    lc->initialized = true;
    g_shutdown_signal = 0;
    return SURGISIM_OK;
}

surgisim_status_t surgisim_lifecycle_install_signals(surgisim_lifecycle_t *lc) {
    if (lc == NULL || !lc->initialized) {
        return SURGISIM_ERR_INVALID_ARG;
    }
#ifdef _WIN32
    if (signal(SIGINT, surgisim_signal_handler) == SIG_ERR) {
        return SURGISIM_ERR_IO;
    }
    if (signal(SIGTERM, surgisim_signal_handler) == SIG_ERR) {
        return SURGISIM_ERR_IO;
    }
#else
    struct sigaction sa;
    sa.sa_handler = surgisim_signal_handler;
    sigemptyset(&sa.sa_mask);
    sa.sa_flags = 0; /* No SA_RESTART so MsgReceive() unblocks with EINTR */
    if (sigaction(SIGINT, &sa, NULL) != 0) {
        return SURGISIM_ERR_IO;
    }
    if (sigaction(SIGTERM, &sa, NULL) != 0) {
        return SURGISIM_ERR_IO;
    }
#endif
    return SURGISIM_OK;
}

bool surgisim_lifecycle_should_stop(const surgisim_lifecycle_t *lc) {
    if (lc == NULL) {
        return true;
    }
    return lc->shutdown_requested || (g_shutdown_signal != 0);
}

void surgisim_lifecycle_request_stop(surgisim_lifecycle_t *lc) {
    if (lc != NULL) {
        lc->shutdown_requested = true;
    }
}

void surgisim_lifecycle_cleanup(surgisim_lifecycle_t *lc) {
    if (lc != NULL) {
        lc->initialized = false;
    }
}
