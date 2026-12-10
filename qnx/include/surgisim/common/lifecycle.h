#ifndef SURGISIM_COMMON_LIFECYCLE_H
#define SURGISIM_COMMON_LIFECYCLE_H

#include <stdbool.h>
#include "surgisim/status/status_codes.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    SURGISIM_PROC_SUPERVISOR = 1,
    SURGISIM_PROC_GATEWAY = 2,
    SURGISIM_PROC_MONITOR = 3
} surgisim_process_role_t;

typedef struct {
    surgisim_process_role_t role;
    const char *process_name;
    volatile bool shutdown_requested;
    bool initialized;
} surgisim_lifecycle_t;

surgisim_status_t surgisim_lifecycle_init(
    surgisim_lifecycle_t *lc,
    surgisim_process_role_t role,
    const char *process_name
);

surgisim_status_t surgisim_lifecycle_install_signals(surgisim_lifecycle_t *lc);
bool surgisim_lifecycle_should_stop(const surgisim_lifecycle_t *lc);
void surgisim_lifecycle_request_stop(surgisim_lifecycle_t *lc);
void surgisim_lifecycle_cleanup(surgisim_lifecycle_t *lc);

#ifdef __cplusplus
}
#endif

#endif /* SURGISIM_COMMON_LIFECYCLE_H */
