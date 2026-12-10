#ifndef SURGISIM_SUPERVISOR_SAFETY_ENGINE_H
#define SURGISIM_SUPERVISOR_SAFETY_ENGINE_H

#include <stdbool.h>
#include <stdint.h>
#include "surgisim/config/policy_config.h"
#include "surgisim/status/status_codes.h"

#ifdef __cplusplus
extern "C" {
#endif

#define SURGISIM_MAX_TRIGGERED_RULES 8U

typedef struct {
    char request_id[32];
    char organ_id[32];
    char action_type[32];
    char coordinate_frame[32];
    char policy_version[SURGISIM_POLICY_VERSION_MAX];
    char policy_sha256[SURGISIM_POLICY_FINGERPRINT_MAX];
    double x;
    double y;
    double z;
    double patient_baseline_risk;
} surgisim_action_proposal_t;

typedef struct {
    bool in_bounds;
    double min_zone_distance;
    double min_proximity_ratio;
    double min_arterial_proximity;
    double min_neural_proximity;
    bool critical_zone_penetrated;
} surgisim_geometry_eval_t;

typedef struct {
    char request_id[32];
    surgisim_safety_outcome_t outcome;
    uint32_t triggered_count;
    char triggered_rule_ids[SURGISIM_MAX_TRIGGERED_RULES][32];
    char primary_reason_code[48];
    char policy_version[SURGISIM_POLICY_VERSION_MAX];
    char policy_sha256[SURGISIM_POLICY_FINGERPRINT_MAX];
    uint64_t eval_duration_ns;
    bool deadline_met;
} surgisim_safety_decision_t;

typedef struct {
    surgisim_policy_bundle_t policy;
    uint64_t decision_deadline_ns;
    bool initialized;
    bool fault_inhibited;
    bool monitor_supervision_required;
    bool monitor_healthy;
    uint64_t last_monitor_contact_ns;
    uint64_t monitor_timeout_ns;
} surgisim_safety_engine_t;

surgisim_status_t surgisim_safety_engine_init(
    surgisim_safety_engine_t *eng,
    const surgisim_policy_bundle_t *policy,
    uint64_t decision_deadline_ns
);

void surgisim_safety_engine_set_fault_inhibit(surgisim_safety_engine_t *eng, bool inhibit);
void surgisim_safety_engine_configure_monitor(
    surgisim_safety_engine_t *eng,
    bool supervision_required,
    uint64_t monitor_timeout_ns
);
void surgisim_safety_engine_update_monitor_heartbeat(
    surgisim_safety_engine_t *eng,
    bool healthy,
    uint64_t now_ns
);

surgisim_status_t surgisim_geometry_evaluate(
    const surgisim_policy_organ_t *organ,
    double x, double y, double z,
    surgisim_geometry_eval_t *out_eval
);

surgisim_status_t surgisim_safety_engine_evaluate(
    const surgisim_safety_engine_t *eng,
    const surgisim_action_proposal_t *proposal,
    uint64_t simulated_delay_ns,
    surgisim_safety_decision_t *out_decision
);

#ifdef __cplusplus
}
#endif

#endif /* SURGISIM_SUPERVISOR_SAFETY_ENGINE_H */
