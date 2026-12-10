#include "surgisim/common/lifecycle.h"
#include <signal.h>
#include <stddef.h>

static surgisim_lifecycle_t *g_active_lc = NULL;

static void surgisim_signal_handler(int signum) {
    (void)signum;
    if (g_active_lc != NULL) {
        g_active_lc->shutdown_requested = true;
    }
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
    return SURGISIM_OK;
}

surgisim_status_t surgisim_lifecycle_install_signals(surgisim_lifecycle_t *lc) {
    if (lc == NULL || !lc->initialized) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    g_active_lc = lc;
    if (signal(SIGINT, surgisim_signal_handler) == SIG_ERR) {
        return SURGISIM_ERR_IO;
    }
    if (signal(SIGTERM, surgisim_signal_handler) == SIG_ERR) {
        return SURGISIM_ERR_IO;
    }
    return SURGISIM_OK;
}

bool surgisim_lifecycle_should_stop(const surgisim_lifecycle_t *lc) {
    if (lc == NULL) {
        return true;
    }
    return lc->shutdown_requested;
}

void surgisim_lifecycle_request_stop(surgisim_lifecycle_t *lc) {
    if (lc != NULL) {
        lc->shutdown_requested = true;
    }
}

void surgisim_lifecycle_cleanup(surgisim_lifecycle_t *lc) {
    if (lc != NULL) {
        if (g_active_lc == lc) {
            g_active_lc = NULL;
        }
        lc->initialized = false;
    }
}
