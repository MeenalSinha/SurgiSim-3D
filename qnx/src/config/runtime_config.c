#include "surgisim/config/runtime_config.h"
#include "surgisim/config/json_min.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define SURGISIM_MAX_CFG_FILE_BYTES 16384U

surgisim_status_t surgisim_runtime_config_resolve_path(
    int argc,
    char **argv,
    char *out_path,
    uint32_t out_size
) {
    int i;
    int seen_config = 0;
    const char *env_path;

    if (out_path == NULL || out_size == 0U) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    out_path[0] = '\0';

    for (i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--config") == 0) {
            if (seen_config || i + 1 >= argc || argv[i + 1][0] == '\0' ||
                strlen(argv[i + 1]) >= out_size) {
                return SURGISIM_ERR_CONFIG_INVALID;
            }
            snprintf(out_path, out_size, "%s", argv[i + 1]);
            seen_config = 1;
            i++;
        }
    }
    if (seen_config) {
        return SURGISIM_OK;
    }

    env_path = getenv(SURGISIM_ENV_CONFIG_PATH);
    if (env_path != NULL && env_path[0] != '\0') {
        if (strlen(env_path) >= out_size) {
            return SURGISIM_ERR_CONFIG_INVALID;
        }
        snprintf(out_path, out_size, "%s", env_path);
        return SURGISIM_OK;
    }

    return SURGISIM_ERR_CONFIG_MISSING;
}

static bool is_valid_env(const char *env) {
    return strcmp(env, "development") == 0 ||
           strcmp(env, "staging") == 0 ||
           strcmp(env, "production") == 0 ||
           strcmp(env, "test") == 0;
}

static bool is_relative_path(const char *p) {
    if (p[0] == '/' || p[0] == '\\') {
        return false;
    }
    if (((p[0] >= 'A' && p[0] <= 'Z') || (p[0] >= 'a' && p[0] <= 'z')) && p[1] == ':') {
        return false;
    }
    return true;
}

static surgisim_status_t resolve_policy_path(
    const char *cfg_path,
    const char *raw_policy,
    char *out_policy,
    uint32_t out_size
) {
    const char *last_fwd;
    const char *last_back;
    const char *sep;
    size_t dir_len;
    int n;

    if (raw_policy[0] == '\0' || strstr(raw_policy, "..") != NULL) {
        return SURGISIM_ERR_CONFIG_INVALID;
    }
    if (!is_relative_path(raw_policy)) {
        if (strlen(raw_policy) >= out_size) {
            return SURGISIM_ERR_CONFIG_INVALID;
        }
        snprintf(out_policy, out_size, "%s", raw_policy);
        return SURGISIM_OK;
    }

    last_fwd = strrchr(cfg_path, '/');
    last_back = strrchr(cfg_path, '\\');
    sep = (last_fwd > last_back) ? last_fwd : last_back;
    if (sep == NULL) {
        if (strlen(raw_policy) >= out_size) {
            return SURGISIM_ERR_CONFIG_INVALID;
        }
        snprintf(out_policy, out_size, "%s", raw_policy);
        return SURGISIM_OK;
    }

    dir_len = (size_t)(sep - cfg_path + 1);
    n = snprintf(out_policy, out_size, "%.*s%s", (int)dir_len, cfg_path, raw_policy);
    if (n < 0 || (uint32_t)n >= out_size) {
        return SURGISIM_ERR_CONFIG_INVALID;
    }
    return SURGISIM_OK;
}

surgisim_status_t surgisim_runtime_config_load(
    const char *path,
    surgisim_runtime_config_t *out_cfg
) {
    char buf[SURGISIM_MAX_CFG_FILE_BYTES];
    char raw_policy[SURGISIM_MAX_PATH_LEN];
    char log_lvl_str[32];
    surgisim_status_t st;

    if (path == NULL || out_cfg == NULL) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    memset(out_cfg, 0, sizeof(*out_cfg));

    st = surgisim_json_read_file(path, buf, sizeof(buf), NULL);
    if (st != SURGISIM_OK) {
        return st;
    }

    if ((st = surgisim_json_get_string(buf, "environment", out_cfg->environment, sizeof(out_cfg->environment))) != SURGISIM_OK ||
        !is_valid_env(out_cfg->environment)) {
        return (st != SURGISIM_OK) ? st : SURGISIM_ERR_CONFIG_INVALID;
    }

    if ((st = surgisim_json_get_string(buf, "target_arch", out_cfg->target_arch, sizeof(out_cfg->target_arch))) != SURGISIM_OK ||
        out_cfg->target_arch[0] == '\0') {
        return (st != SURGISIM_OK) ? st : SURGISIM_ERR_CONFIG_INVALID;
    }

    if ((st = surgisim_json_get_string(buf, "supervisor_service_name", out_cfg->supervisor_service_name, sizeof(out_cfg->supervisor_service_name))) != SURGISIM_OK ||
        out_cfg->supervisor_service_name[0] == '\0') {
        return (st != SURGISIM_OK) ? st : SURGISIM_ERR_CONFIG_INVALID;
    }

    if ((st = surgisim_json_get_string(buf, "gateway_service_name", out_cfg->gateway_service_name, sizeof(out_cfg->gateway_service_name))) != SURGISIM_OK ||
        out_cfg->gateway_service_name[0] == '\0') {
        return (st != SURGISIM_OK) ? st : SURGISIM_ERR_CONFIG_INVALID;
    }

    if ((st = surgisim_json_get_string(buf, "monitor_service_name", out_cfg->monitor_service_name, sizeof(out_cfg->monitor_service_name))) != SURGISIM_OK ||
        out_cfg->monitor_service_name[0] == '\0') {
        return (st != SURGISIM_OK) ? st : SURGISIM_ERR_CONFIG_INVALID;
    }

    if ((st = surgisim_json_get_string(buf, "policy_bundle_path", raw_policy, sizeof(raw_policy))) != SURGISIM_OK) {
        return st;
    }
    if ((st = resolve_policy_path(path, raw_policy, out_cfg->policy_bundle_path, sizeof(out_cfg->policy_bundle_path))) != SURGISIM_OK) {
        return st;
    }

    if ((st = surgisim_json_get_string(buf, "log_level", log_lvl_str, sizeof(log_lvl_str))) != SURGISIM_OK) {
        return st;
    }
    if ((st = surgisim_parse_log_level(log_lvl_str, &out_cfg->log_level)) != SURGISIM_OK) {
        return st;
    }

    if ((st = surgisim_json_get_uint32(buf, "max_message_bytes", &out_cfg->max_message_bytes)) != SURGISIM_OK ||
        out_cfg->max_message_bytes < 64U || out_cfg->max_message_bytes > 65536U) {
        return (st != SURGISIM_OK) ? st : SURGISIM_ERR_CONFIG_INVALID;
    }

    if ((st = surgisim_json_get_uint32(buf, "ipc_timeout_ms", &out_cfg->ipc_timeout_ms)) != SURGISIM_OK ||
        out_cfg->ipc_timeout_ms < 1U || out_cfg->ipc_timeout_ms > 60000U) {
        return (st != SURGISIM_OK) ? st : SURGISIM_ERR_CONFIG_INVALID;
    }

    if ((st = surgisim_json_get_uint32(buf, "supervisor_priority", &out_cfg->supervisor_priority)) != SURGISIM_OK ||
        (st = surgisim_json_get_uint32(buf, "gateway_priority", &out_cfg->gateway_priority)) != SURGISIM_OK ||
        (st = surgisim_json_get_uint32(buf, "monitor_priority", &out_cfg->monitor_priority)) != SURGISIM_OK) {
        return st;
    }

    if (out_cfg->gateway_priority == 0U ||
        out_cfg->supervisor_priority <= out_cfg->gateway_priority ||
        out_cfg->monitor_priority <= out_cfg->supervisor_priority) {
        return SURGISIM_ERR_CONFIG_INVALID;
    }

    if ((st = surgisim_json_get_uint64(buf, "decision_deadline_ns", &out_cfg->decision_deadline_ns)) != SURGISIM_OK ||
        out_cfg->decision_deadline_ns == 0ULL) {
        return (st != SURGISIM_OK) ? st : SURGISIM_ERR_CONFIG_INVALID;
    }

    if ((st = surgisim_json_get_uint32(buf, "consecutive_miss_threshold", &out_cfg->consecutive_miss_threshold)) != SURGISIM_OK ||
        out_cfg->consecutive_miss_threshold == 0U) {
        return (st != SURGISIM_OK) ? st : SURGISIM_ERR_CONFIG_INVALID;
    }

    if ((st = surgisim_json_get_uint32(buf, "watchdog_interval_ms", &out_cfg->watchdog_interval_ms)) != SURGISIM_OK ||
        out_cfg->watchdog_interval_ms == 0U) {
        return (st != SURGISIM_OK) ? st : SURGISIM_ERR_CONFIG_INVALID;
    }

    if ((st = surgisim_json_get_uint32(buf, "missed_heartbeat_threshold", &out_cfg->missed_heartbeat_threshold)) != SURGISIM_OK ||
        out_cfg->missed_heartbeat_threshold == 0U) {
        return (st != SURGISIM_OK) ? st : SURGISIM_ERR_CONFIG_INVALID;
    }

    if ((st = surgisim_json_get_uint32(buf, "recovery_required_checks", &out_cfg->recovery_required_checks)) != SURGISIM_OK ||
        out_cfg->recovery_required_checks == 0U) {
        return (st != SURGISIM_OK) ? st : SURGISIM_ERR_CONFIG_INVALID;
    }

    if ((st = surgisim_json_get_bool(buf, "monitor_supervision_required", &out_cfg->monitor_supervision_required)) != SURGISIM_OK) {
        return st;
    }

    if ((st = surgisim_json_get_bool(buf, "allow_ipc_shutdown", &out_cfg->allow_ipc_shutdown)) != SURGISIM_OK) {
        return st;
    }

    if ((st = surgisim_json_get_uint32(buf, "event_ring_capacity", &out_cfg->event_ring_capacity)) != SURGISIM_OK ||
        out_cfg->event_ring_capacity == 0U || out_cfg->event_ring_capacity > SURGISIM_EVENT_RING_MAX) {
        return (st != SURGISIM_OK) ? st : SURGISIM_ERR_CONFIG_INVALID;
    }

    if ((st = surgisim_json_get_uint64_array(buf, "histogram_buckets_ns", out_cfg->histogram_buckets_ns,
            SURGISIM_HIST_MAX_BUCKETS, &out_cfg->histogram_bucket_count)) != SURGISIM_OK ||
        out_cfg->histogram_bucket_count == 0U) {
        return (st != SURGISIM_OK) ? st : SURGISIM_ERR_CONFIG_INVALID;
    }
    for (uint32_t bi = 0U; bi < out_cfg->histogram_bucket_count; bi++) {
        if (out_cfg->histogram_buckets_ns[bi] == 0ULL ||
            (bi > 0U && out_cfg->histogram_buckets_ns[bi] <= out_cfg->histogram_buckets_ns[bi - 1U])) {
            return SURGISIM_ERR_CONFIG_INVALID;
        }
    }

    if ((st = surgisim_json_get_string(buf, "tcp_listen_host", out_cfg->tcp_listen_host, sizeof(out_cfg->tcp_listen_host))) != SURGISIM_OK ||
        out_cfg->tcp_listen_host[0] == '\0') {
        return (st != SURGISIM_OK) ? st : SURGISIM_ERR_CONFIG_INVALID;
    }

    if ((st = surgisim_json_get_uint32(buf, "tcp_listen_port", &out_cfg->tcp_listen_port)) != SURGISIM_OK ||
        out_cfg->tcp_listen_port == 0U || out_cfg->tcp_listen_port > 65535U) {
        return (st != SURGISIM_OK) ? st : SURGISIM_ERR_CONFIG_INVALID;
    }

    if ((st = surgisim_json_get_string(buf, "hmac_key_env_var", out_cfg->hmac_key_env_var, sizeof(out_cfg->hmac_key_env_var))) != SURGISIM_OK ||
        out_cfg->hmac_key_env_var[0] == '\0') {
        return (st != SURGISIM_OK) ? st : SURGISIM_ERR_CONFIG_INVALID;
    }

    return SURGISIM_OK;
}
