#include "surgisim/rt/scheduler.h"
#include <stdio.h>
#include <string.h>

#ifdef __QNX__
#include <errno.h>
#include <sched.h>

surgisim_status_t surgisim_rt_apply_scheduling(
    int priority,
    surgisim_sched_status_t *out_status
) {
    struct sched_param param, verify;
    int min_p, max_p, actual_pol;

    if (out_status == NULL || priority <= 0) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    memset(out_status, 0, sizeof(*out_status));
    out_status->configured_priority = priority;
    snprintf(out_status->policy_name, sizeof(out_status->policy_name), "%s", "SCHED_FIFO");

    min_p = sched_get_priority_min(SCHED_FIFO);
    max_p = sched_get_priority_max(SCHED_FIFO);
    if (min_p == -1 || max_p == -1 || priority < min_p || priority > max_p) {
        return SURGISIM_ERR_CONFIG_INVALID;
    }

    memset(&param, 0, sizeof(param));
    param.sched_priority = priority;
    if (sched_setscheduler(0, SCHED_FIFO, &param) == -1) {
        return (errno == EPERM) ? SURGISIM_ERR_IO : SURGISIM_ERR_CONFIG_INVALID;
    }

    actual_pol = sched_getscheduler(0);
    if (actual_pol != SCHED_FIFO || sched_getparam(0, &verify) == -1 ||
        verify.sched_priority != priority) {
        return SURGISIM_ERR_IO;
    }

    out_status->rt_active = true;
    out_status->policy_id = actual_pol;
    out_status->effective_priority = verify.sched_priority;
    return SURGISIM_OK;
}
#else
surgisim_status_t surgisim_rt_apply_scheduling(
    int priority,
    surgisim_sched_status_t *out_status
) {
    if (out_status == NULL || priority <= 0) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    memset(out_status, 0, sizeof(*out_status));
    out_status->configured_priority = priority;
    snprintf(out_status->policy_name, sizeof(out_status->policy_name), "%s", "HOST_NON_RT");
    out_status->rt_active = false;
    return SURGISIM_ERR_NOT_READY;
}
#endif

surgisim_status_t surgisim_deadline_tracker_init(
    surgisim_deadline_tracker_t *dt,
    uint64_t deadline_ns,
    uint32_t consecutive_miss_threshold
) {
    if (dt == NULL || deadline_ns == 0ULL || consecutive_miss_threshold == 0U) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    memset(dt, 0, sizeof(*dt));
    dt->deadline_ns = deadline_ns;
    dt->consecutive_miss_threshold = consecutive_miss_threshold;
    return SURGISIM_OK;
}

surgisim_status_t surgisim_deadline_tracker_record(
    surgisim_deadline_tracker_t *dt,
    uint64_t duration_ns,
    bool *out_met
) {
    bool met;
    if (dt == NULL || dt->deadline_ns == 0ULL) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    met = (duration_ns <= dt->deadline_ns);
    dt->total_evals++;
    if (duration_ns > dt->max_duration_ns) {
        dt->max_duration_ns = duration_ns;
    }
    if (met) {
        dt->consecutive_misses = 0U;
    } else {
        dt->deadline_misses++;
        dt->consecutive_misses++;
        if (dt->consecutive_misses >= dt->consecutive_miss_threshold) {
            dt->miss_threshold_exceeded = true;
        }
    }
    if (out_met != NULL) {
        *out_met = met;
    }
    return SURGISIM_OK;
}
