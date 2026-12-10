#include "surgisim/monitor/watchdog.h"
#include <stdio.h>
#include <string.h>

const char *surgisim_wd_state_str(surgisim_wd_state_t st) {
    switch (st) {
        case SURGISIM_WD_INITIALIZING:     return "INITIALIZING";
        case SURGISIM_WD_HEALTHY:          return "HEALTHY";
        case SURGISIM_WD_DEGRADED:         return "DEGRADED";
        case SURGISIM_WD_FAULT_DETECTED:   return "FAULT_DETECTED";
        case SURGISIM_WD_FAULT_LATCHED:    return "FAULT_LATCHED";
        case SURGISIM_WD_RECOVERY_PENDING: return "RECOVERY_PENDING";
        default:                           return "UNKNOWN";
    }
}

surgisim_status_t surgisim_watchdog_init(
    surgisim_watchdog_t *wd,
    uint32_t missed_heartbeat_threshold,
    uint32_t recovery_required_checks
) {
    if (wd == NULL || missed_heartbeat_threshold == 0U || recovery_required_checks == 0U) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    memset(wd, 0, sizeof(*wd));
    wd->state = SURGISIM_WD_INITIALIZING;
    wd->missed_heartbeat_threshold = missed_heartbeat_threshold;
    wd->recovery_required_checks = recovery_required_checks;
    snprintf(wd->supervisor.process_name, sizeof(wd->supervisor.process_name), "%s", "qnx_supervisor");
    snprintf(wd->gateway.process_name, sizeof(wd->gateway.process_name), "%s", "qnx_gateway");
    wd->supervisor.expected_seq = 1ULL;
    wd->gateway.expected_seq = 1ULL;
    return SURGISIM_OK;
}

static surgisim_proc_health_t *find_proc(surgisim_watchdog_t *wd, const char *name) {
    if (strcmp(name, "qnx_supervisor") == 0) return &wd->supervisor;
    if (strcmp(name, "qnx_gateway") == 0)    return &wd->gateway;
    return NULL;
}

surgisim_status_t surgisim_watchdog_record_heartbeat(
    surgisim_watchdog_t *wd,
    const char *process_name,
    uint64_t seq,
    uint64_t timestamp_ns
) {
    surgisim_proc_health_t *proc;
    if (wd == NULL || process_name == NULL || seq == 0ULL) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    proc = find_proc(wd, process_name);
    if (proc == NULL) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    /* Reject stale/duplicate sequence or backward timestamp */
    if (seq <= proc->last_seq || timestamp_ns < proc->last_heartbeat_ns) {
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }
    proc->last_seq = seq;
    proc->expected_seq = seq + 1ULL;
    proc->last_heartbeat_ns = timestamp_ns;
    proc->missed_count = 0U;
    proc->healthy = true;

    /* Never auto-clear FAULT_LATCHED on a single heartbeat */
    if (wd->state == SURGISIM_WD_INITIALIZING || wd->state == SURGISIM_WD_DEGRADED) {
        if (wd->supervisor.healthy) {
            wd->state = SURGISIM_WD_HEALTHY;
        }
    }
    return SURGISIM_OK;
}

void surgisim_watchdog_latch_fault(surgisim_watchdog_t *wd, const char *reason) {
    if (wd == NULL) return;
    if (wd->state != SURGISIM_WD_FAULT_LATCHED) {
        wd->latched_count++;
    }
    wd->state = SURGISIM_WD_FAULT_LATCHED;
    wd->recovery_healthy_streak = 0U;
    snprintf(wd->fault_reason, sizeof(wd->fault_reason), "%s", (reason != NULL) ? reason : "CRITICAL_FAULT");
}

void surgisim_watchdog_record_miss(
    surgisim_watchdog_t *wd,
    const char *process_name,
    const char *reason
) {
    surgisim_proc_health_t *proc;
    if (wd == NULL || process_name == NULL) return;
    proc = find_proc(wd, process_name);
    if (proc == NULL) return;

    proc->missed_count++;
    proc->healthy = false;
    wd->trips_count++;

    if (wd->state == SURGISIM_WD_FAULT_LATCHED) {
        return;
    }
    if (proc->missed_count >= wd->missed_heartbeat_threshold) {
        surgisim_watchdog_latch_fault(wd, (reason != NULL) ? reason : "HEARTBEAT_THRESHOLD_EXCEEDED");
    } else {
        wd->state = SURGISIM_WD_FAULT_DETECTED;
        snprintf(wd->fault_reason, sizeof(wd->fault_reason), "%s", (reason != NULL) ? reason : "HEARTBEAT_MISSED");
    }
}

surgisim_status_t surgisim_watchdog_begin_recovery(surgisim_watchdog_t *wd) {
    if (wd == NULL) return SURGISIM_ERR_INVALID_ARG;
    if (wd->state != SURGISIM_WD_FAULT_LATCHED && wd->state != SURGISIM_WD_FAULT_DETECTED) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    wd->state = SURGISIM_WD_RECOVERY_PENDING;
    wd->recovery_healthy_streak = 0U;
    return SURGISIM_OK;
}

surgisim_status_t surgisim_watchdog_complete_recovery_check(surgisim_watchdog_t *wd, bool checks_passed) {
    if (wd == NULL || wd->state != SURGISIM_WD_RECOVERY_PENDING) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    if (!checks_passed) {
        surgisim_watchdog_latch_fault(wd, "RECOVERY_CHECK_FAILED");
        return SURGISIM_ERR_NOT_READY;
    }
    wd->recovery_healthy_streak++;
    if (wd->recovery_healthy_streak >= wd->recovery_required_checks) {
        wd->state = SURGISIM_WD_HEALTHY;
        wd->fault_reason[0] = '\0';
        wd->supervisor.missed_count = 0U;
        wd->supervisor.healthy = true;
    }
    return SURGISIM_OK;
}

bool surgisim_watchdog_allows_operation(const surgisim_watchdog_t *wd) {
    if (wd == NULL) return false;
    return wd->state == SURGISIM_WD_HEALTHY;
}
