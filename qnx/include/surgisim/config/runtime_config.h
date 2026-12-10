#ifndef SURGISIM_CONFIG_RUNTIME_CONFIG_H
#define SURGISIM_CONFIG_RUNTIME_CONFIG_H

#include <stdbool.h>
#include <stdint.h>
#include "surgisim/logging/logger.h"
#include "surgisim/status/status_codes.h"
#include "surgisim/telemetry/telemetry.h"

#ifdef __cplusplus
extern "C" {
#endif

#define SURGISIM_MAX_PATH_LEN   256
#define SURGISIM_MAX_NAME_LEN   64
#define SURGISIM_ENV_CONFIG_PATH "SURGISIM_QNX_CONFIG"

typedef struct {
    char environment[SURGISIM_MAX_NAME_LEN];
    char target_arch[SURGISIM_MAX_NAME_LEN];
    char supervisor_service_name[SURGISIM_MAX_NAME_LEN];
    char gateway_service_name[SURGISIM_MAX_NAME_LEN];
    char monitor_service_name[SURGISIM_MAX_NAME_LEN];
    char policy_bundle_path[SURGISIM_MAX_PATH_LEN];
    surgisim_log_level_t log_level;
    uint32_t max_message_bytes;
    uint32_t ipc_timeout_ms;
    uint32_t supervisor_priority;
    uint32_t gateway_priority;
    uint32_t monitor_priority;
    uint64_t decision_deadline_ns;
    uint32_t consecutive_miss_threshold;
    uint32_t watchdog_interval_ms;
    uint32_t missed_heartbeat_threshold;
    uint32_t recovery_required_checks;
    bool monitor_supervision_required;
    bool allow_ipc_shutdown;
    uint32_t event_ring_capacity;
    uint32_t histogram_bucket_count;
    uint64_t histogram_buckets_ns[SURGISIM_HIST_MAX_BUCKETS];
    char tcp_listen_host[SURGISIM_MAX_NAME_LEN];
    uint32_t tcp_listen_port;
    char hmac_key_env_var[SURGISIM_MAX_NAME_LEN];
} surgisim_runtime_config_t;

/*
 * Resolve config path from explicit CLI arg or SURGISIM_QNX_CONFIG env var.
 * Fails with SURGISIM_ERR_CONFIG_MISSING if neither is provided.
 */
surgisim_status_t surgisim_runtime_config_resolve_path(
    int argc,
    char **argv,
    char *out_path,
    uint32_t out_size
);

/*
 * Load and strictly validate runtime configuration.
 * Missing, malformed, or out-of-range fields fail explicitly.
 */
surgisim_status_t surgisim_runtime_config_load(
    const char *path,
    surgisim_runtime_config_t *out_cfg
);

#ifdef __cplusplus
}
#endif

#endif /* SURGISIM_CONFIG_RUNTIME_CONFIG_H */
