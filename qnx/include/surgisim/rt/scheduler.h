#ifndef SURGISIM_RT_SCHEDULER_H
#define SURGISIM_RT_SCHEDULER_H

#include <stdbool.h>
#include <stdint.h>
#include "surgisim/status/status_codes.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    bool rt_active;
    int configured_priority;
    int effective_priority;
    int policy_id;
    char policy_name[16];
} surgisim_sched_status_t;

typedef struct {
    uint64_t deadline_ns;
    uint32_t consecutive_miss_threshold;
    uint64_t total_evals;
    uint64_t deadline_misses;
    uint32_t consecutive_misses;
    uint64_t max_duration_ns;
    bool miss_threshold_exceeded;
} surgisim_deadline_tracker_t;

surgisim_status_t surgisim_rt_apply_scheduling(
    int priority,
    surgisim_sched_status_t *out_status
);

surgisim_status_t surgisim_deadline_tracker_init(
    surgisim_deadline_tracker_t *dt,
    uint64_t deadline_ns,
    uint32_t consecutive_miss_threshold
);

surgisim_status_t surgisim_deadline_tracker_record(
    surgisim_deadline_tracker_t *dt,
    uint64_t duration_ns,
    bool *out_met
);

#ifdef __cplusplus
}
#endif

#endif /* SURGISIM_RT_SCHEDULER_H */
