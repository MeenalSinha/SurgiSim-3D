#include "surgisim/telemetry/telemetry.h"
#include <string.h>

const char *surgisim_event_type_str(surgisim_event_type_t type) {
    switch (type) {
        case SURGISIM_EVT_PROCESS_START:           return "PROCESS_START";
        case SURGISIM_EVT_PROCESS_READY:           return "PROCESS_READY";
        case SURGISIM_EVT_PROCESS_STOP:            return "PROCESS_STOP";
        case SURGISIM_EVT_PROCESS_FAILURE:         return "PROCESS_FAILURE";
        case SURGISIM_EVT_SAFETY_DECISION:         return "SAFETY_DECISION_GENERATED";
        case SURGISIM_EVT_ACTION_BLOCKED:          return "ACTION_BLOCKED";
        case SURGISIM_EVT_INVALID_ACTION_REJECTED: return "INVALID_ACTION_REJECTED";
        case SURGISIM_EVT_SCHEDULING_APPLIED:      return "SCHEDULING_APPLIED";
        case SURGISIM_EVT_SCHEDULING_FAILURE:      return "SCHEDULING_FAILURE";
        case SURGISIM_EVT_DEADLINE_MET:            return "DEADLINE_MET";
        case SURGISIM_EVT_DEADLINE_MISSED:         return "DEADLINE_MISSED";
        case SURGISIM_EVT_HEARTBEAT_RECEIVED:      return "HEARTBEAT_RECEIVED";
        case SURGISIM_EVT_HEARTBEAT_MISSED:        return "HEARTBEAT_MISSED";
        case SURGISIM_EVT_WATCHDOG_TRIPPED:        return "WATCHDOG_TRIPPED";
        case SURGISIM_EVT_FAULT_LATCHED:           return "FAULT_LATCHED";
        case SURGISIM_EVT_RECOVERY_STARTED:        return "RECOVERY_STARTED";
        case SURGISIM_EVT_RECOVERY_COMPLETED:      return "RECOVERY_COMPLETED";
        case SURGISIM_EVT_IPC_ERROR:               return "IPC_ERROR";
        case SURGISIM_EVT_CONFIG_LOADED:           return "CONFIGURATION_LOADED";
        case SURGISIM_EVT_CONFIG_REJECTED:         return "CONFIGURATION_REJECTED";
        default:                                   return "UNKNOWN_EVENT";
    }
}

surgisim_status_t surgisim_event_ring_init(surgisim_event_ring_t *ring, uint32_t capacity) {
    if (ring == NULL || capacity == 0U || capacity > SURGISIM_EVENT_RING_MAX) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    memset(ring, 0, sizeof(*ring));
    ring->capacity = capacity;
    ring->next_seq = 1ULL;
    return SURGISIM_OK;
}

surgisim_status_t surgisim_event_ring_push(surgisim_event_ring_t *ring, const surgisim_event_t *evt) {
    uint32_t slot;
    if (ring == NULL || ring->capacity == 0U || evt == NULL) {
        return SURGISIM_ERR_INVALID_ARG;
    }

    if (ring->count == ring->capacity) {
        /* Explicit overflow policy: drop oldest; track critical drops explicitly */
        uint32_t oldest = (ring->head + ring->capacity - ring->count) % ring->capacity;
        if (ring->entries[oldest].severity == SURGISIM_SEV_CRITICAL) {
            ring->critical_events_dropped++;
        }
        ring->events_dropped++;
        ring->overflow_count++;
    } else {
        ring->count++;
    }

    slot = ring->head;
    ring->entries[slot] = *evt;
    ring->entries[slot].schema_version = SURGISIM_EVENT_SCHEMA_VER;
    ring->entries[slot].event_seq = ring->next_seq++;
    ring->head = (ring->head + 1U) % ring->capacity;
    ring->events_recorded++;
    return SURGISIM_OK;
}

uint32_t surgisim_event_ring_read_since(
    const surgisim_event_ring_t *ring,
    uint64_t min_seq,
    surgisim_event_t *out_events,
    uint32_t max_out
) {
    uint32_t start, i, copied = 0U;
    if (ring == NULL || out_events == NULL || max_out == 0U || ring->count == 0U) {
        return 0U;
    }
    start = (ring->head + ring->capacity - ring->count) % ring->capacity;
    for (i = 0U; i < ring->count && copied < max_out; i++) {
        uint32_t idx = (start + i) % ring->capacity;
        if (ring->entries[idx].event_seq >= min_seq) {
            out_events[copied++] = ring->entries[idx];
        }
    }
    return copied;
}

surgisim_status_t surgisim_hist_init(
    surgisim_latency_hist_t *hist,
    const uint64_t *upper_bounds_ns,
    uint32_t bucket_count
) {
    uint32_t i;
    if (hist == NULL || upper_bounds_ns == NULL ||
        bucket_count == 0U || bucket_count > SURGISIM_HIST_MAX_BUCKETS) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    memset(hist, 0, sizeof(*hist));
    hist->bucket_count = bucket_count;
    hist->min_ns = UINT64_MAX;

    for (i = 0U; i < bucket_count; i++) {
        if (upper_bounds_ns[i] == 0ULL || (i > 0U && upper_bounds_ns[i] <= upper_bounds_ns[i - 1U])) {
            return SURGISIM_ERR_CONFIG_INVALID;
        }
        hist->upper_bounds_ns[i] = upper_bounds_ns[i];
    }
    return SURGISIM_OK;
}

surgisim_status_t surgisim_hist_record(
    surgisim_latency_hist_t *hist,
    uint64_t duration_ns,
    bool deadline_met
) {
    uint32_t i;
    if (hist == NULL || hist->bucket_count == 0U) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    hist->sample_count++;
    if (duration_ns < hist->min_ns) hist->min_ns = duration_ns;
    if (duration_ns > hist->max_ns) hist->max_ns = duration_ns;
    if (UINT64_MAX - hist->sum_ns < duration_ns) {
        hist->sum_ns = UINT64_MAX;
    } else {
        hist->sum_ns += duration_ns;
    }
    if (!deadline_met) {
        hist->deadline_misses++;
    }

    for (i = 0U; i < hist->bucket_count; i++) {
        if (duration_ns <= hist->upper_bounds_ns[i]) {
            hist->bucket_counts[i]++;
            return SURGISIM_OK;
        }
    }
    hist->bucket_counts[hist->bucket_count]++; /* Overflow bucket */
    return SURGISIM_OK;
}
