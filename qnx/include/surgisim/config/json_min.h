#ifndef SURGISIM_CONFIG_JSON_MIN_H
#define SURGISIM_CONFIG_JSON_MIN_H

#include <stdbool.h>
#include <stdint.h>
#include "surgisim/status/status_codes.h"

#ifdef __cplusplus
extern "C" {
#endif

/*
 * Strict, bounded, zero-dependency JSON key-lookup parser for flat/nested
 * configuration objects. Avoids dynamic allocation in runtime paths.
 */
surgisim_status_t surgisim_json_read_file(
    const char *path,
    char *out_buf,
    uint32_t buf_size,
    uint32_t *out_len
);

surgisim_status_t surgisim_json_get_string(
    const char *json,
    const char *key,
    char *out_val,
    uint32_t out_size
);

surgisim_status_t surgisim_json_get_uint32(
    const char *json,
    const char *key,
    uint32_t *out_val
);

surgisim_status_t surgisim_json_get_uint64(
    const char *json,
    const char *key,
    uint64_t *out_val
);

surgisim_status_t surgisim_json_get_bool(
    const char *json,
    const char *key,
    bool *out_val
);

surgisim_status_t surgisim_json_get_uint64_array(
    const char *json,
    const char *key,
    uint64_t *out_arr,
    uint32_t max_elems,
    uint32_t *out_count
);

#ifdef __cplusplus
}
#endif

#endif /* SURGISIM_CONFIG_JSON_MIN_H */
