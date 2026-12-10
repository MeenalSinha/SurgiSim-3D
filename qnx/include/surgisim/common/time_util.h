#ifndef SURGISIM_COMMON_TIME_UTIL_H
#define SURGISIM_COMMON_TIME_UTIL_H

#include <stdint.h>
#include "surgisim/status/status_codes.h"

#ifdef __cplusplus
extern "C" {
#endif

surgisim_status_t surgisim_monotonic_ns(uint64_t *out_ns);
surgisim_status_t surgisim_utc_iso8601(char *buf, uint32_t buf_len);

#ifdef __cplusplus
}
#endif

#endif /* SURGISIM_COMMON_TIME_UTIL_H */
