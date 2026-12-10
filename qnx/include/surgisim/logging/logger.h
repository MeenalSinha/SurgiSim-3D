#ifndef SURGISIM_LOGGING_LOGGER_H
#define SURGISIM_LOGGING_LOGGER_H

#include "surgisim/status/status_codes.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    SURGISIM_LOG_DEBUG = 0,
    SURGISIM_LOG_INFO = 1,
    SURGISIM_LOG_WARN = 2,
    SURGISIM_LOG_ERROR = 3,
    SURGISIM_LOG_CRITICAL = 4
} surgisim_log_level_t;

surgisim_status_t surgisim_logger_init(const char *process_name, surgisim_log_level_t min_level);
void surgisim_log_event(
    surgisim_log_level_t level,
    const char *category,
    const char *correlation_id,
    surgisim_status_t code,
    const char *message
);
surgisim_status_t surgisim_parse_log_level(const char *level_str, surgisim_log_level_t *out_level);

#ifdef __cplusplus
}
#endif

#endif /* SURGISIM_LOGGING_LOGGER_H */
