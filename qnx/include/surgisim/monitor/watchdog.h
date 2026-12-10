#ifndef SURGISIM_MONITOR_WATCHDOG_H
#define SURGISIM_MONITOR_WATCHDOG_H

#include <stdbool.h>
#include <stdint.h>
#include "surgisim/status/status_codes.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    SURGISIM_WD_INITIALIZING     = 0,
    SURGISIM_WD_HEALTHY          = 1,
    SURGISIM_WD_DEGRADED         = 2,
    SURGISIM_WD_FAULT_DETECTED   = 3,
    SURGISIM_WD_FAULT_LATCHED    = 4,
    SURGISIM_WD_RECOVERY_PENDING = 5
} surgisim_wd_state_t;

typedef struct {
    char process_name[32];
    uint64_t expected_seq;
    uint64_t last_seq;
    uint64_t last_heartbeat_ns;
    uint32_t missed_count;
    bool healthy;
} surgisim_proc_health_t;

typedef struct {
    surgisim_wd_state_t state;
    uint32_t missed_heartbeat_threshold;
    uint32_t recovery_required_checks;
    uint32_t recovery_healthy_streak;
    char fault_reason[64];
    uint64_t trips_count;
    uint64_t latched_count;
    surgisim_proc_health_t supervisor;
    surgisim_proc_health_t gateway;
} surgisim_watchdog_t;

surgisim_status_t surgisim_watchdog_init(
    surgisim_watchdog_t *wd,
    uint32_t missed_heartbeat_threshold,
    uint32_t recovery_required_checks
);

surgisim_status_t surgisim_watchdog_record_heartbeat(
    surgisim_watchdog_t *wd,
    const char *process_name,
    uint64_t seq,
    uint64_t timestamp_ns
);

void surgisim_watchdog_record_miss(
    surgisim_watchdog_t *wd,
    const char *process_name,
    const char *reason
);

void surgisim_watchdog_latch_fault(
    surgisim_watchdog_t *wd,
    const char *reason
);

surgisim_status_t surgisim_watchdog_begin_recovery(surgisim_watchdog_t *wd);
surgisim_status_t surgisim_watchdog_complete_recovery_check(surgisim_watchdog_t *wd, bool checks_passed);
bool surgisim_watchdog_allows_operation(const surgisim_watchdog_t *wd);
const char *surgisim_wd_state_str(surgisim_wd_state_t st);

#ifdef __cplusplus
}
#endif

#endif /* SURGISIM_MONITOR_WATCHDOG_H */
