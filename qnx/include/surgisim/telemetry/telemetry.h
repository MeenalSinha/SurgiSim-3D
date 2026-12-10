#ifndef SURGISIM_TELEMETRY_H
#define SURGISIM_TELEMETRY_H

#include <stdbool.h>
#include <stdint.h>
#include "surgisim/config/policy_config.h"
#include "surgisim/status/status_codes.h"

#ifdef __cplusplus
extern "C" {
#endif

#define SURGISIM_EVENT_SCHEMA_VER 1U
#define SURGISIM_EVENT_RING_MAX   256U
#define SURGISIM_HIST_MAX_BUCKETS 16U

typedef enum {
    SURGISIM_EVT_PROCESS_START           = 1,
    SURGISIM_EVT_PROCESS_READY           = 2,
    SURGISIM_EVT_PROCESS_STOP            = 3,
    SURGISIM_EVT_PROCESS_FAILURE         = 4,
    SURGISIM_EVT_SAFETY_DECISION         = 5,
    SURGISIM_EVT_ACTION_BLOCKED          = 6,
    SURGISIM_EVT_INVALID_ACTION_REJECTED = 7,
    SURGISIM_EVT_SCHEDULING_APPLIED      = 8,
    SURGISIM_EVT_SCHEDULING_FAILURE      = 9,
    SURGISIM_EVT_DEADLINE_MET            = 10,
    SURGISIM_EVT_DEADLINE_MISSED         = 11,
    SURGISIM_EVT_HEARTBEAT_RECEIVED      = 12,
    SURGISIM_EVT_HEARTBEAT_MISSED        = 13,
    SURGISIM_EVT_WATCHDOG_TRIPPED        = 14,
    SURGISIM_EVT_FAULT_LATCHED           = 15,
    SURGISIM_EVT_RECOVERY_STARTED        = 16,
    SURGISIM_EVT_RECOVERY_COMPLETED      = 17,
    SURGISIM_EVT_IPC_ERROR               = 18,
    SURGISIM_EVT_CONFIG_LOADED           = 19,
    SURGISIM_EVT_CONFIG_REJECTED         = 20
} surgisim_event_type_t;

typedef enum {
    SURGISIM_SEV_INFO     = 1,
    SURGISIM_SEV_WARN     = 2,
    SURGISIM_SEV_ERROR    = 3,
    SURGISIM_SEV_CRITICAL = 4
} surgisim_event_severity_t;

typedef struct {
    uint32_t schema_version;
    uint64_t event_seq;
    surgisim_event_type_t event_type;
    surgisim_event_severity_t severity;
    char process_name[32];
    uint64_t timestamp_ns;
    char correlation_id[32];
    char reason_code[48];
    char rule_id[32];
    char policy_version[SURGISIM_POLICY_VERSION_MAX];
    uint64_t duration_ns;
} surgisim_event_t;

typedef struct {
    surgisim_event_t entries[SURGISIM_EVENT_RING_MAX];
    uint32_t capacity;
    uint32_t head;
    uint32_t count;
    uint64_t next_seq;
    uint64_t events_recorded;
    uint64_t events_dropped;
    uint64_t critical_events_dropped;
    uint64_t overflow_count;
} surgisim_event_ring_t;

typedef struct {
    uint32_t bucket_count; /* Number of upper bounds; +1 overflow bucket */
    uint64_t upper_bounds_ns[SURGISIM_HIST_MAX_BUCKETS];
    uint64_t bucket_counts[SURGISIM_HIST_MAX_BUCKETS + 1U];
    uint64_t sample_count;
    uint64_t min_ns;
    uint64_t max_ns;
    uint64_t sum_ns;
    uint64_t deadline_misses;
} surgisim_latency_hist_t;

typedef struct {
    uint64_t total_requests;
    uint64_t allow_count;
    uint64_t flag_count;
    uint64_t block_count;
    uint64_t rejected_count;
    uint64_t deadline_misses;
    uint64_t max_duration_ns;
    uint64_t heartbeats_received;
    uint64_t heartbeats_missed;
    uint64_t watchdog_trips;
    uint64_t latched_faults;
    uint64_t events_recorded;
    uint64_t events_dropped;
} surgisim_metrics_snapshot_t;

const char *surgisim_event_type_str(surgisim_event_type_t type);

surgisim_status_t surgisim_event_ring_init(surgisim_event_ring_t *ring, uint32_t capacity);
surgisim_status_t surgisim_event_ring_push(surgisim_event_ring_t *ring, const surgisim_event_t *evt);
uint32_t surgisim_event_ring_read_since(
    const surgisim_event_ring_t *ring,
    uint64_t min_seq,
    surgisim_event_t *out_events,
    uint32_t max_out
);

surgisim_status_t surgisim_hist_init(
    surgisim_latency_hist_t *hist,
    const uint64_t *upper_bounds_ns,
    uint32_t bucket_count
);
surgisim_status_t surgisim_hist_record(
    surgisim_latency_hist_t *hist,
    uint64_t duration_ns,
    bool deadline_met
);

#ifdef __cplusplus
}
#endif

#endif /* SURGISIM_TELEMETRY_H */
