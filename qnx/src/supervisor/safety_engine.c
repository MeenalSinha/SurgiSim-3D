#include "surgisim/supervisor/safety_engine.h"
#include "surgisim/common/time_util.h"
#include <math.h>
#include <stdio.h>
#include <string.h>

static bool is_allowed_action_type(const char *t) {
    return strcmp(t, "incision") == 0 ||
           strcmp(t, "probe") == 0 ||
           strcmp(t, "biopsy") == 0 ||
           strcmp(t, "cauterize") == 0;
}

static const surgisim_policy_organ_t *find_organ(
    const surgisim_policy_bundle_t *policy,
    const char *organ_id
) {
    uint32_t i;
    for (i = 0U; i < policy->organ_count; i++) {
        if (strcmp(policy->organs[i].organ_id, organ_id) == 0) {
            return &policy->organs[i];
        }
    }
    return NULL;
}

surgisim_status_t surgisim_safety_engine_init(
    surgisim_safety_engine_t *eng,
    const surgisim_policy_bundle_t *policy,
    uint64_t decision_deadline_ns
) {
    if (eng == NULL || policy == NULL || decision_deadline_ns == 0ULL ||
        policy->organ_count == 0U || policy->rule_count == 0U) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    memset(eng, 0, sizeof(*eng));
    eng->policy = *policy;
    eng->decision_deadline_ns = decision_deadline_ns;
    eng->initialized = true;
    eng->fault_inhibited = false;
    return SURGISIM_OK;
}

void surgisim_safety_engine_set_fault_inhibit(surgisim_safety_engine_t *eng, bool inhibit) {
    if (eng != NULL) {
        eng->fault_inhibited = inhibit;
    }
}

void surgisim_safety_engine_configure_monitor(
    surgisim_safety_engine_t *eng,
    bool supervision_required,
    uint64_t monitor_timeout_ns
) {
    if (eng != NULL) {
        eng->monitor_supervision_required = supervision_required;
        eng->monitor_timeout_ns = monitor_timeout_ns;
        eng->monitor_healthy = false;
        eng->last_monitor_contact_ns = 0ULL;
    }
}

void surgisim_safety_engine_update_monitor_heartbeat(
    surgisim_safety_engine_t *eng,
    bool healthy,
    uint64_t now_ns
) {
    if (eng != NULL) {
        eng->monitor_healthy = healthy;
        eng->last_monitor_contact_ns = now_ns;
    }
}

surgisim_status_t surgisim_geometry_evaluate(
    const surgisim_policy_organ_t *organ,
    double x, double y, double z,
    surgisim_geometry_eval_t *out_eval
) {
    uint32_t i;
    if (organ == NULL || out_eval == NULL || !isfinite(x) || !isfinite(y) || !isfinite(z)) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    memset(out_eval, 0, sizeof(*out_eval));
    out_eval->in_bounds = (x >= organ->min_x && x <= organ->max_x &&
                           y >= organ->min_y && y <= organ->max_y &&
                           z >= organ->min_z && z <= organ->max_z);
    out_eval->min_zone_distance = 1e9;
    out_eval->min_proximity_ratio = 1e9;
    out_eval->min_arterial_proximity = 1e9;
    out_eval->min_neural_proximity = 1e9;
    out_eval->critical_zone_penetrated = false;

    for (i = 0U; i < organ->zone_count; i++) {
        const surgisim_policy_zone_t *zn = &organ->zones[i];
        double dx = x - zn->center_x;
        double dy = y - zn->center_y;
        double dz = z - zn->center_z;
        double dist = sqrt((dx * dx) + (dy * dy) + (dz * dz));
        double ratio = dist / zn->radius;

        if (dist < out_eval->min_zone_distance) {
            out_eval->min_zone_distance = dist;
        }
        if (ratio < out_eval->min_proximity_ratio) {
            out_eval->min_proximity_ratio = ratio;
        }
        if (ratio <= 1.0 && strcmp(zn->criticality, "critical") == 0) {
            out_eval->critical_zone_penetrated = true;
        }
        if ((strcmp(zn->zone_type, "artery") == 0 || strcmp(zn->zone_type, "major_vessel") == 0) &&
            ratio < out_eval->min_arterial_proximity) {
            out_eval->min_arterial_proximity = ratio;
        }
        if ((strcmp(zn->zone_type, "nerve") == 0 || strcmp(zn->zone_type, "nerve_region") == 0) &&
            ratio < out_eval->min_neural_proximity) {
            out_eval->min_neural_proximity = ratio;
        }
    }
    return SURGISIM_OK;
}

static bool rule_matches(
    const surgisim_policy_rule_t *rule,
    const surgisim_geometry_eval_t *geom,
    double baseline_risk
) {
    switch (rule->condition_type) {
        case SURGISIM_COND_BOUNDS_VIOLATION:
            return !geom->in_bounds;
        case SURGISIM_COND_ZONE_PENETRATION:
            return geom->critical_zone_penetrated;
        case SURGISIM_COND_ARTERIAL_PROXIMITY:
            return geom->min_arterial_proximity < rule->threshold;
        case SURGISIM_COND_NEURAL_PROXIMITY:
            return geom->min_neural_proximity < rule->threshold;
        case SURGISIM_COND_RISK_THRESHOLD:
            return baseline_risk >= rule->threshold;
        default:
            return false;
    }
}

surgisim_status_t surgisim_safety_engine_evaluate(
    const surgisim_safety_engine_t *eng,
    const surgisim_action_proposal_t *proposal,
    uint64_t simulated_delay_ns,
    surgisim_safety_decision_t *out_decision
) {
    uint64_t t_start = 0ULL, t_end = 0ULL;
    const surgisim_policy_organ_t *organ;
    surgisim_geometry_eval_t geom;
    surgisim_safety_outcome_t worst = SURGISIM_DECISION_ALLOW;
    bool matched_any = false;
    uint32_t i;

    if (eng == NULL || !eng->initialized || proposal == NULL || out_decision == NULL) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    memset(out_decision, 0, sizeof(*out_decision));
    snprintf(out_decision->request_id, sizeof(out_decision->request_id), "%s", proposal->request_id);
    snprintf(out_decision->policy_version, sizeof(out_decision->policy_version), "%s", eng->policy.policy_version);
    snprintf(out_decision->policy_sha256, sizeof(out_decision->policy_sha256), "%s", eng->policy.sha256_hex);

    /* Fail closed if watchdog fault is latched */
    if (eng->fault_inhibited) {
        out_decision->outcome = SURGISIM_DECISION_BLOCK;
        snprintf(out_decision->primary_reason_code, sizeof(out_decision->primary_reason_code), "%s", "FAULT_LATCHED_INHIBIT");
        out_decision->deadline_met = true;
        return SURGISIM_OK;
    }

    if (surgisim_monotonic_ns(&t_start) != SURGISIM_OK) {
        out_decision->outcome = SURGISIM_DECISION_BLOCK;
        snprintf(out_decision->primary_reason_code, sizeof(out_decision->primary_reason_code), "%s", "CLOCK_FAILURE");
        return SURGISIM_ERR_IO;
    }

    /* Fail closed if mandatory monitor supervision is unavailable or timed out */
    if (eng->monitor_supervision_required) {
        if (!eng->monitor_healthy || eng->last_monitor_contact_ns == 0ULL ||
            (eng->monitor_timeout_ns > 0ULL && t_start >= eng->last_monitor_contact_ns &&
             (t_start - eng->last_monitor_contact_ns) > eng->monitor_timeout_ns)) {
            out_decision->outcome = SURGISIM_DECISION_BLOCK;
            snprintf(out_decision->primary_reason_code, sizeof(out_decision->primary_reason_code), "%s", "MONITOR_UNAVAILABLE_FAIL_CLOSED");
            out_decision->deadline_met = true;
            return SURGISIM_OK;
        }
    }

    /* Validate proposal fields, finite numbers, policy version & SHA-256 parity */
    if (proposal->request_id[0] == '\0' ||
        !is_allowed_action_type(proposal->action_type) ||
        !isfinite(proposal->x) || !isfinite(proposal->y) || !isfinite(proposal->z) ||
        !isfinite(proposal->patient_baseline_risk) ||
        proposal->patient_baseline_risk < 0.0 || proposal->patient_baseline_risk > 1.0 ||
        strcmp(proposal->policy_version, eng->policy.policy_version) != 0 ||
        strcmp(proposal->policy_sha256, eng->policy.sha256_hex) != 0) {
        out_decision->outcome = SURGISIM_DECISION_BLOCK;
        snprintf(out_decision->primary_reason_code, sizeof(out_decision->primary_reason_code), "%s", "INVALID_PROPOSAL_OR_POLICY_MISMATCH");
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }

    organ = find_organ(&eng->policy, proposal->organ_id);
    if (organ == NULL || strcmp(proposal->coordinate_frame, organ->coordinate_frame) != 0) {
        out_decision->outcome = SURGISIM_DECISION_BLOCK;
        snprintf(out_decision->primary_reason_code, sizeof(out_decision->primary_reason_code), "%s", "UNSUPPORTED_ORGAN_OR_FRAME");
        return SURGISIM_ERR_PROTOCOL_INVALID;
    }

    if (surgisim_geometry_evaluate(organ, proposal->x, proposal->y, proposal->z, &geom) != SURGISIM_OK) {
        out_decision->outcome = SURGISIM_DECISION_BLOCK;
        snprintf(out_decision->primary_reason_code, sizeof(out_decision->primary_reason_code), "%s", "GEOMETRY_EVAL_ERROR");
        return SURGISIM_ERR_INVALID_ARG;
    }

    /* Deterministic rule evaluation (rules pre-sorted priority ASC, rule_id ASC) */
    for (i = 0U; i < eng->policy.rule_count; i++) {
        const surgisim_policy_rule_t *r = &eng->policy.rules[i];
        if (rule_matches(r, &geom, proposal->patient_baseline_risk)) {
            if (!matched_any) {
                matched_any = true;
                worst = r->outcome;
                snprintf(out_decision->primary_reason_code, sizeof(out_decision->primary_reason_code), "%s", r->reason_code);
            } else if ((int)r->outcome > (int)worst) {
                /* BLOCK (3) > FLAG (2) > ALLOW (1) */
                worst = r->outcome;
                snprintf(out_decision->primary_reason_code, sizeof(out_decision->primary_reason_code), "%s", r->reason_code);
            }
            if (out_decision->triggered_count < SURGISIM_MAX_TRIGGERED_RULES) {
                snprintf(out_decision->triggered_rule_ids[out_decision->triggered_count++], 32U, "%s", r->rule_id);
            }
        }
    }

    if (!matched_any) {
        /* Explicit unmatched policy behavior (never implicit ALLOW) */
        worst = eng->policy.unmatched_outcome;
        snprintf(out_decision->primary_reason_code, sizeof(out_decision->primary_reason_code), "%s", "NO_MATCHING_RULE_POLICY");
    }

    (void)surgisim_monotonic_ns(&t_end);
    out_decision->eval_duration_ns = ((t_end >= t_start) ? (t_end - t_start) : 0ULL) + simulated_delay_ns;
    out_decision->deadline_met = (out_decision->eval_duration_ns <= eng->decision_deadline_ns);

    /* Phase 6 Deadline Invariant: Deadline violation MUST NOT return ALLOW */
    if (!out_decision->deadline_met) {
        out_decision->outcome = SURGISIM_DECISION_BLOCK;
        snprintf(out_decision->primary_reason_code, sizeof(out_decision->primary_reason_code), "%s", "DEADLINE_EXCEEDED_FAIL_CLOSED");
    } else {
        out_decision->outcome = worst;
    }

    return SURGISIM_OK;
}
