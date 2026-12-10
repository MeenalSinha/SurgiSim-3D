#include "surgisim/config/policy_config.h"
#include "surgisim/config/json_min.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define SURGISIM_MAX_POLICY_FILE_BYTES 32768U

/* Deterministic 64-bit FNV-1a fingerprint formatted as hex for Phase 3 metadata prep */
static void compute_fingerprint_hex(const char *data, uint32_t len, char *out_hex, uint32_t out_size) {
    uint64_t hash = 14695981039346656037ULL;
    uint32_t i;
    for (i = 0U; i < len; i++) {
        hash ^= (uint8_t)data[i];
        hash *= 1099511628211ULL;
    }
    snprintf(out_hex, out_size, "%016llx", (unsigned long long)hash);
}

surgisim_status_t surgisim_policy_meta_load(
    const char *policy_path,
    surgisim_policy_meta_t *out_meta
) {
    char buf[SURGISIM_MAX_POLICY_FILE_BYTES];
    uint32_t len = 0U;
    unsigned long major = 0UL;
    char *endptr = NULL;
    surgisim_status_t st;

    if (policy_path == NULL || policy_path[0] == '\0' || out_meta == NULL) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    memset(out_meta, 0, sizeof(*out_meta));

    st = surgisim_json_read_file(policy_path, buf, sizeof(buf), &len);
    if (st == SURGISIM_ERR_CONFIG_MISSING) {
        return SURGISIM_ERR_POLICY_MISSING;
    }
    if (st != SURGISIM_OK) {
        return SURGISIM_ERR_POLICY_INVALID;
    }

    st = surgisim_json_get_string(
        buf, "policy_version", out_meta->policy_version, sizeof(out_meta->policy_version)
    );
    if (st != SURGISIM_OK || out_meta->policy_version[0] == '\0') {
        return SURGISIM_ERR_POLICY_INVALID;
    }

    major = strtoul(out_meta->policy_version, &endptr, 10);
    if (endptr == out_meta->policy_version || *endptr != '.' ||
        major != SURGISIM_SUPPORTED_POLICY_MAJOR) {
        return SURGISIM_ERR_POLICY_INVALID;
    }
    out_meta->major_version = (uint32_t)major;

    st = surgisim_json_get_uint32(buf, "rule_count", &out_meta->rule_count);
    if (st != SURGISIM_OK || out_meta->rule_count == 0U) {
        return SURGISIM_ERR_POLICY_INVALID;
    }

    compute_fingerprint_hex(buf, len, out_meta->fingerprint_hex, sizeof(out_meta->fingerprint_hex));
    return SURGISIM_OK;
}
