#ifndef SURGISIM_CONFIG_POLICY_CONFIG_H
#define SURGISIM_CONFIG_POLICY_CONFIG_H

#include <stdbool.h>
#include <stdint.h>
#include "surgisim/crypto/sha256.h"
#include "surgisim/status/status_codes.h"

#ifdef __cplusplus
extern "C" {
#endif

#define SURGISIM_POLICY_VERSION_MAX      32U
#define SURGISIM_POLICY_FINGERPRINT_MAX  SURGISIM_SHA256_HEX_LEN
#define SURGISIM_SUPPORTED_POLICY_MAJOR  1U
#define SURGISIM_SUPPORTED_SCHEMA_VER    1U
#define SURGISIM_POLICY_MAX_ORGANS       8U
#define SURGISIM_POLICY_MAX_ZONES        16U
#define SURGISIM_POLICY_MAX_RULES        32U
#define SURGISIM_POLICY_ID_MAX           48U

typedef enum {
    SURGISIM_DECISION_ALLOW = 1,
    SURGISIM_DECISION_FLAG  = 2,
    SURGISIM_DECISION_BLOCK = 3
} surgisim_safety_outcome_t;

typedef enum {
    SURGISIM_COND_BOUNDS_VIOLATION = 1,
    SURGISIM_COND_ZONE_PENETRATION = 2,
    SURGISIM_COND_ARTERIAL_PROXIMITY = 3,
    SURGISIM_COND_NEURAL_PROXIMITY   = 4,
    SURGISIM_COND_RISK_THRESHOLD     = 5
} surgisim_rule_condition_t;

typedef struct {
    char zone_id[SURGISIM_POLICY_ID_MAX];
    char zone_type[32];
    char criticality[16];
    double center_x;
    double center_y;
    double center_z;
    double radius;
} surgisim_policy_zone_t;

typedef struct {
    char organ_id[32];
    char coordinate_frame[32];
    char units[32];
    double min_x, max_x;
    double min_y, max_y;
    double min_z, max_z;
    uint32_t zone_count;
    surgisim_policy_zone_t zones[SURGISIM_POLICY_MAX_ZONES];
} surgisim_policy_organ_t;

typedef struct {
    char rule_id[32];
    uint32_t priority;
    surgisim_rule_condition_t condition_type;
    char criticality_match[16];
    double threshold;
    surgisim_safety_outcome_t outcome;
    char reason_code[48];
    char guideline_ref[64];
} surgisim_policy_rule_t;

typedef struct {
    uint32_t schema_version;
    char policy_id[SURGISIM_POLICY_ID_MAX];
    char policy_version[SURGISIM_POLICY_VERSION_MAX];
    uint32_t major_version;
    surgisim_safety_outcome_t unmatched_outcome; /* Never ALLOW */
    uint32_t organ_count;
    surgisim_policy_organ_t organs[SURGISIM_POLICY_MAX_ORGANS];
    uint32_t rule_count;
    surgisim_policy_rule_t rules[SURGISIM_POLICY_MAX_RULES];
    char sha256_hex[SURGISIM_POLICY_FINGERPRINT_MAX];
} surgisim_policy_bundle_t;

/* Backwards-compatible Phase 3 metadata struct */
typedef struct {
    char policy_version[SURGISIM_POLICY_VERSION_MAX];
    char fingerprint_hex[SURGISIM_POLICY_FINGERPRINT_MAX];
    uint32_t rule_count;
    uint32_t major_version;
} surgisim_policy_meta_t;

surgisim_status_t surgisim_policy_bundle_load(
    const char *policy_path,
    surgisim_policy_bundle_t *out_bundle
);

surgisim_status_t surgisim_policy_meta_load(
    const char *policy_path,
    surgisim_policy_meta_t *out_meta
);

const char *surgisim_outcome_str(surgisim_safety_outcome_t outcome);

#ifdef __cplusplus
}
#endif

#endif /* SURGISIM_CONFIG_POLICY_CONFIG_H */
