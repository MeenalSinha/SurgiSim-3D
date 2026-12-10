#include "surgisim/logging/logger.h"
#include "surgisim/common/time_util.h"
#include <stdio.h>
#include <string.h>

static char g_proc_name[64] = "unknown";
static surgisim_log_level_t g_min_level = SURGISIM_LOG_INFO;

static const char *level_to_str(surgisim_log_level_t lvl) {
    switch (lvl) {
        case SURGISIM_LOG_DEBUG:    return "debug";
        case SURGISIM_LOG_INFO:     return "info";
        case SURGISIM_LOG_WARN:     return "warn";
        case SURGISIM_LOG_ERROR:    return "error";
        case SURGISIM_LOG_CRITICAL: return "critical";
        default:                    return "info";
    }
}

surgisim_status_t surgisim_logger_init(const char *process_name, surgisim_log_level_t min_level) {
    if (process_name == NULL || process_name[0] == '\0') {
        return SURGISIM_ERR_INVALID_ARG;
    }
    snprintf(g_proc_name, sizeof(g_proc_name), "%s", process_name);
    g_min_level = min_level;
    return SURGISIM_OK;
}

surgisim_status_t surgisim_parse_log_level(const char *level_str, surgisim_log_level_t *out_level) {
    if (level_str == NULL || out_level == NULL) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    if (strcmp(level_str, "DEBUG") == 0 || strcmp(level_str, "debug") == 0) {
        *out_level = SURGISIM_LOG_DEBUG;
        return SURGISIM_OK;
    }
    if (strcmp(level_str, "INFO") == 0 || strcmp(level_str, "info") == 0) {
        *out_level = SURGISIM_LOG_INFO;
        return SURGISIM_OK;
    }
    if (strcmp(level_str, "WARN") == 0 || strcmp(level_str, "warn") == 0) {
        *out_level = SURGISIM_LOG_WARN;
        return SURGISIM_OK;
    }
    if (strcmp(level_str, "ERROR") == 0 || strcmp(level_str, "error") == 0) {
        *out_level = SURGISIM_LOG_ERROR;
        return SURGISIM_OK;
    }
    if (strcmp(level_str, "CRITICAL") == 0 || strcmp(level_str, "critical") == 0) {
        *out_level = SURGISIM_LOG_CRITICAL;
        return SURGISIM_OK;
    }
    return SURGISIM_ERR_CONFIG_INVALID;
}

void surgisim_log_event(
    surgisim_log_level_t level,
    const char *category,
    const char *correlation_id,
    surgisim_status_t code,
    const char *message
) {
    char ts[32] = "1970-01-01T00:00:00Z";
    const char *cat = (category != NULL) ? category : "general";
    const char *corr = (correlation_id != NULL && correlation_id[0] != '\0') ? correlation_id : "-";
    const char *msg = (message != NULL) ? message : "";

    if (level < g_min_level) {
        return;
    }
    (void)surgisim_utc_iso8601(ts, sizeof(ts));

    fprintf(
        stderr,
        "{\"ts\":\"%s\",\"level\":\"%s\",\"process\":\"%s\",\"category\":\"%s\","
        "\"correlation_id\":\"%s\",\"code\":\"%s\",\"msg\":\"%s\"}\n",
        ts, level_to_str(level), g_proc_name, cat, corr, surgisim_status_str(code), msg
    );
    fflush(stderr);
}
