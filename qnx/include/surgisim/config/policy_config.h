#ifndef SURGISIM_CONFIG_POLICY_CONFIG_H
#define SURGISIM_CONFIG_POLICY_CONFIG_H

#include <stdint.h>
#include "surgisim/status/status_codes.h"

#ifdef __cplusplus
extern "C" {
#endif

#define SURGISIM_POLICY_VERSION_MAX 32
#define SURGISIM_POLICY_FINGERPRINT_MAX 65
#define SURGISIM_SUPPORTED_POLICY_MAJOR 1U

typedef struct {
    char policy_version[SURGISIM_POLICY_VERSION_MAX];
    char fingerprint_hex[SURGISIM_POLICY_FINGERPRINT_MAX];
    uint32_t rule_count;
    uint32_t major_version;
} surgisim_policy_meta_t;

/*
 * Phase 3 Policy Preparation:
 * Locate, parse, and validate policy bundle metadata and version.
 * Never substitutes a default policy if missing or invalid.
 */
surgisim_status_t surgisim_policy_meta_load(
    const char *policy_path,
    surgisim_policy_meta_t *out_meta
);

#ifdef __cplusplus
}
#endif

#endif /* SURGISIM_CONFIG_POLICY_CONFIG_H */
