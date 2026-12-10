#include <math.h>
#include <stdio.h>
#include <string.h>
#include "test_harness.h"
#include "surgisim/common/time_util.h"
#include "surgisim/crypto/sha256.h"
#include "surgisim/config/policy_config.h"
#include "surgisim/config/runtime_config.h"
#include "surgisim/supervisor/safety_engine.h"
#include "surgisim/rt/scheduler.h"
#include "surgisim/monitor/watchdog.h"
#include "surgisim/telemetry/telemetry.h"
#include "surgisim/protocol/ipc_messages.h"

static void test_sha256_nist_vectors(void) {
    char hex[SURGISIM_SHA256_HEX_LEN];

    /* NIST FIPS 180-4 empty string */
    TEST_ASSERT(surgisim_sha256_hex((const uint8_t *)"", 0U, hex) == SURGISIM_OK);
    TEST_ASSERT(strcmp(hex, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855") == 0);

    /* NIST FIPS 180-4 "abc" */
    TEST_ASSERT(surgisim_sha256_hex((const uint8_t *)"abc", 3U, hex) == SURGISIM_OK);
    TEST_ASSERT(strcmp(hex, "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad") == 0);

    /* 56-byte vector */
    const char *v56 = "abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq";
    TEST_ASSERT(surgisim_sha256_hex((const uint8_t *)v56, strlen(v56), hex) == SURGISIM_OK);
    TEST_ASSERT(strcmp(hex, "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1") == 0);
}

static void test_safety_engine_and_deadlines(void) {
    surgisim_policy_bundle_t policy;
    surgisim_safety_engine_t eng;
    surgisim_action_proposal_t prop;
    surgisim_safety_decision_t dec1, dec2;
    surgisim_deadline_tracker_t dt;
    surgisim_sched_status_t sched;
    bool met = false;

    TEST_ASSERT(surgisim_policy_bundle_load("qnx/config/safety_policy.example.json", &policy) == SURGISIM_OK);
    TEST_ASSERT(surgisim_safety_engine_init(&eng, &policy, 5000000ULL) == SURGISIM_OK);

    /* Prepare base valid proposal */
    memset(&prop, 0, sizeof(prop));
    snprintf(prop.request_id, sizeof(prop.request_id), "%s", "REQ-001");
    snprintf(prop.organ_id, sizeof(prop.organ_id), "%s", "liver");
    snprintf(prop.action_type, sizeof(prop.action_type), "%s", "incision");
    snprintf(prop.coordinate_frame, sizeof(prop.coordinate_frame), "%s", "organ_local_cartesian");
    snprintf(prop.policy_version, sizeof(prop.policy_version), "%s", policy.policy_version);
    snprintf(prop.policy_sha256, sizeof(prop.policy_sha256), "%s", policy.sha256_hex);
    prop.patient_baseline_risk = 0.10;

    /* 1. Safe far-field coordinate -> ALLOW (deterministic across repeated calls) */
    prop.x = -5.0; prop.y = -5.0; prop.z = -5.0;
    TEST_ASSERT(surgisim_safety_engine_evaluate(&eng, &prop, 0ULL, &dec1) == SURGISIM_OK);
    TEST_ASSERT(surgisim_safety_engine_evaluate(&eng, &prop, 0ULL, &dec2) == SURGISIM_OK);
    TEST_ASSERT(dec1.outcome == SURGISIM_DECISION_ALLOW);
    TEST_ASSERT(dec2.outcome == SURGISIM_DECISION_ALLOW);
    TEST_ASSERT(dec1.deadline_met == true);

    /* 2. Portal vein center (0.1, 0.2, 0.0) -> BLOCK */
    prop.x = 0.1; prop.y = 0.2; prop.z = 0.0;
    TEST_ASSERT(surgisim_safety_engine_evaluate(&eng, &prop, 0ULL, &dec1) == SURGISIM_OK);
    TEST_ASSERT(dec1.outcome == SURGISIM_DECISION_BLOCK);
    TEST_ASSERT(strcmp(dec1.primary_reason_code, "CRITICAL_ZONE_PENETRATION") == 0);

    /* 3. Arterial proximity (outside radius 0.22, within 1.4x) -> FLAG */
    prop.x = 0.36; prop.y = 0.2; prop.z = 0.0;
    TEST_ASSERT(surgisim_safety_engine_evaluate(&eng, &prop, 0ULL, &dec1) == SURGISIM_OK);
    TEST_ASSERT(dec1.outcome == SURGISIM_DECISION_FLAG);

    /* 4. Bounds violation -> BLOCK */
    prop.x = 15.0; prop.y = 0.0; prop.z = 0.0;
    TEST_ASSERT(surgisim_safety_engine_evaluate(&eng, &prop, 0ULL, &dec1) == SURGISIM_OK);
    TEST_ASSERT(dec1.outcome == SURGISIM_DECISION_BLOCK);

    /* 5. Policy SHA-256 mismatch -> rejected & BLOCK */
    prop.x = -5.0; prop.y = -5.0; prop.z = -5.0;
    prop.policy_sha256[0] = (prop.policy_sha256[0] == 'a') ? 'b' : 'a';
    TEST_ASSERT(surgisim_safety_engine_evaluate(&eng, &prop, 0ULL, &dec1) == SURGISIM_ERR_PROTOCOL_INVALID);
    TEST_ASSERT(dec1.outcome == SURGISIM_DECISION_BLOCK);
    snprintf(prop.policy_sha256, sizeof(prop.policy_sha256), "%s", policy.sha256_hex);

    /* 6. NaN coordinate -> rejected & BLOCK */
    prop.x = (double)NAN;
    TEST_ASSERT(surgisim_safety_engine_evaluate(&eng, &prop, 0ULL, &dec1) == SURGISIM_ERR_PROTOCOL_INVALID);
    TEST_ASSERT(dec1.outcome == SURGISIM_DECISION_BLOCK);
    prop.x = -5.0;

    /* 7. Controlled delay exceeding deadline forces BLOCK even on safe coords */
    TEST_ASSERT(surgisim_safety_engine_evaluate(&eng, &prop, 10000000ULL, &dec1) == SURGISIM_OK);
    TEST_ASSERT(dec1.deadline_met == false);
    TEST_ASSERT(dec1.outcome == SURGISIM_DECISION_BLOCK);
    TEST_ASSERT(strcmp(dec1.primary_reason_code, "DEADLINE_EXCEEDED_FAIL_CLOSED") == 0);

    /* 8. Fault inhibit -> BLOCK */
    surgisim_safety_engine_set_fault_inhibit(&eng, true);
    TEST_ASSERT(surgisim_safety_engine_evaluate(&eng, &prop, 0ULL, &dec1) == SURGISIM_OK);
    TEST_ASSERT(dec1.outcome == SURGISIM_DECISION_BLOCK);
    surgisim_safety_engine_set_fault_inhibit(&eng, false);

    /* 8b. Monitor-supervision required: missing/stale monitor MUST BLOCK */
    {
        uint64_t now_ns = 0ULL;
        surgisim_safety_engine_configure_monitor(&eng, true, 1000000000ULL);
        TEST_ASSERT(surgisim_safety_engine_evaluate(&eng, &prop, 0ULL, &dec1) == SURGISIM_OK);
        TEST_ASSERT(dec1.outcome == SURGISIM_DECISION_BLOCK);
        TEST_ASSERT(strcmp(dec1.primary_reason_code, "MONITOR_UNAVAILABLE_FAIL_CLOSED") == 0);

        TEST_ASSERT(surgisim_monotonic_ns(&now_ns) == SURGISIM_OK);
        surgisim_safety_engine_update_monitor_heartbeat(&eng, true, now_ns);
        TEST_ASSERT(surgisim_safety_engine_evaluate(&eng, &prop, 0ULL, &dec1) == SURGISIM_OK);
        TEST_ASSERT(dec1.outcome == SURGISIM_DECISION_ALLOW);

        /* Stale monitor timestamp (> 1s ago) -> BLOCK */
        surgisim_safety_engine_update_monitor_heartbeat(&eng, true, (now_ns > 5000000000ULL) ? (now_ns - 5000000000ULL) : 1ULL);
        TEST_ASSERT(surgisim_safety_engine_evaluate(&eng, &prop, 0ULL, &dec1) == SURGISIM_OK);
        TEST_ASSERT(dec1.outcome == SURGISIM_DECISION_BLOCK);
        surgisim_safety_engine_configure_monitor(&eng, false, 0ULL);
    }

    /* 9. Scheduler & Deadline tracker */
    TEST_ASSERT(surgisim_rt_apply_scheduling(20, &sched) == SURGISIM_ERR_NOT_READY);
    TEST_ASSERT(sched.rt_active == false);
    TEST_ASSERT(surgisim_deadline_tracker_init(&dt, 5000000ULL, 2U) == SURGISIM_OK);
    TEST_ASSERT(surgisim_deadline_tracker_record(&dt, 6000000ULL, &met) == SURGISIM_OK);
    TEST_ASSERT(met == false && dt.miss_threshold_exceeded == false);
    TEST_ASSERT(surgisim_deadline_tracker_record(&dt, 7000000ULL, &met) == SURGISIM_OK);
    TEST_ASSERT(dt.miss_threshold_exceeded == true);
}

static void test_watchdog_state_machine(void) {
    surgisim_watchdog_t wd;
    TEST_ASSERT(surgisim_watchdog_init(&wd, 2U, 2U) == SURGISIM_OK);
    TEST_ASSERT(wd.state == SURGISIM_WD_INITIALIZING);
    TEST_ASSERT(surgisim_watchdog_allows_operation(&wd) == false);

    /* Valid heartbeat transitions to HEALTHY */
    TEST_ASSERT(surgisim_watchdog_record_heartbeat(&wd, "qnx_supervisor", 1ULL, 1000ULL) == SURGISIM_OK);
    TEST_ASSERT(wd.state == SURGISIM_WD_HEALTHY);
    TEST_ASSERT(surgisim_watchdog_allows_operation(&wd) == true);

    /* Stale / duplicate sequence rejected */
    TEST_ASSERT(surgisim_watchdog_record_heartbeat(&wd, "qnx_supervisor", 1ULL, 2000ULL) == SURGISIM_ERR_PROTOCOL_INVALID);

    /* 2 missed heartbeats -> FAULT_LATCHED */
    surgisim_watchdog_record_miss(&wd, "qnx_supervisor", "HB_MISS_1");
    TEST_ASSERT(wd.state == SURGISIM_WD_FAULT_DETECTED);
    surgisim_watchdog_record_miss(&wd, "qnx_supervisor", "HB_MISS_2");
    TEST_ASSERT(wd.state == SURGISIM_WD_FAULT_LATCHED);
    TEST_ASSERT(surgisim_watchdog_allows_operation(&wd) == false);

    /* Single heartbeat MUST NOT auto-clear FAULT_LATCHED */
    TEST_ASSERT(surgisim_watchdog_record_heartbeat(&wd, "qnx_supervisor", 2ULL, 3000ULL) == SURGISIM_OK);
    TEST_ASSERT(wd.state == SURGISIM_WD_FAULT_LATCHED);

    /* Controlled recovery requires 2 healthy checks */
    TEST_ASSERT(surgisim_watchdog_begin_recovery(&wd) == SURGISIM_OK);
    TEST_ASSERT(wd.state == SURGISIM_WD_RECOVERY_PENDING);
    TEST_ASSERT(surgisim_watchdog_complete_recovery_check(&wd, true) == SURGISIM_OK);
    TEST_ASSERT(wd.state == SURGISIM_WD_RECOVERY_PENDING);
    TEST_ASSERT(surgisim_watchdog_complete_recovery_check(&wd, true) == SURGISIM_OK);
    TEST_ASSERT(wd.state == SURGISIM_WD_HEALTHY);
}

static void test_telemetry_ring_and_hist(void) {
    surgisim_event_ring_t ring;
    surgisim_event_t evt, out[4];
    surgisim_latency_hist_t hist;
    const uint64_t bounds[3] = { 100ULL, 500ULL, 1000ULL };
    uint32_t i, nread;

    TEST_ASSERT(surgisim_event_ring_init(&ring, 3U) == SURGISIM_OK);
    for (i = 0U; i < 5U; i++) {
        memset(&evt, 0, sizeof(evt));
        evt.event_type = (i == 0U) ? SURGISIM_EVT_FAULT_LATCHED : SURGISIM_EVT_SAFETY_DECISION;
        evt.severity = (i == 0U) ? SURGISIM_SEV_CRITICAL : SURGISIM_SEV_INFO;
        TEST_ASSERT(surgisim_event_ring_push(&ring, &evt) == SURGISIM_OK);
    }
    TEST_ASSERT(ring.events_recorded == 5ULL);
    TEST_ASSERT(ring.events_dropped == 2ULL);
    TEST_ASSERT(ring.critical_events_dropped == 1ULL);
    nread = surgisim_event_ring_read_since(&ring, 1ULL, out, 4U);
    TEST_ASSERT(nread == 3U);
    TEST_ASSERT(out[0].event_seq == 3ULL);
    TEST_ASSERT(out[2].event_seq == 5ULL);

    TEST_ASSERT(surgisim_hist_init(&hist, bounds, 3U) == SURGISIM_OK);
    TEST_ASSERT(surgisim_hist_record(&hist, 50ULL, true) == SURGISIM_OK);
    TEST_ASSERT(surgisim_hist_record(&hist, 300ULL, true) == SURGISIM_OK);
    TEST_ASSERT(surgisim_hist_record(&hist, 2000ULL, false) == SURGISIM_OK);
    TEST_ASSERT(hist.sample_count == 3ULL);
    TEST_ASSERT(hist.min_ns == 50ULL && hist.max_ns == 2000ULL);
    TEST_ASSERT(hist.bucket_counts[0] == 1ULL && hist.bucket_counts[1] == 1ULL && hist.bucket_counts[3] == 1ULL);
    TEST_ASSERT(hist.deadline_misses == 1ULL);

    /* Overflow saturation check */
    hist.sum_ns = UINT64_MAX - 10ULL;
    TEST_ASSERT(surgisim_hist_record(&hist, 100ULL, true) == SURGISIM_OK);
    TEST_ASSERT(hist.sum_ns == UINT64_MAX);
}

static void test_canonical_sha256_order_invariance(void) {
    surgisim_policy_bundle_t b1, b2;
    const char *p2 = "test_pol_reordered.json";
    FILE *fp;

    TEST_ASSERT(surgisim_policy_bundle_load("qnx/config/safety_policy.example.json", &b1) == SURGISIM_OK);
    fp = fopen(p2, "wb");
    TEST_ASSERT(fp != NULL);
    /* Same semantic organs/zones/rules in reversed JSON array order and compact whitespace */
    fputs("{\"schema_version\":1,\"policy_id\":\"SURGISIM-SAFETY-DEFAULT\",\"policy_version\":\"1.0.0\",\"unmatched_outcome\":\"FLAG\","
          "\"organs\":["
          "{\"organ_id\":\"kidney\",\"coordinate_frame\":\"organ_local_cartesian\",\"units\":\"normalized_units\",\"min_x\":-10,\"max_x\":10,\"min_y\":-10,\"max_y\":10,\"min_z\":-10,\"max_z\":10,\"zones\":[{\"zone_id\":\"renal_artery\",\"zone_type\":\"artery\",\"criticality\":\"critical\",\"center_x\":0,\"center_y\":0,\"center_z\":0.3,\"radius\":0.18}]},"
          "{\"organ_id\":\"brain\",\"coordinate_frame\":\"organ_local_cartesian\",\"units\":\"normalized_units\",\"min_x\":-10,\"max_x\":10,\"min_y\":-10,\"max_y\":10,\"min_z\":-10,\"max_z\":10,\"zones\":[{\"zone_id\":\"motor_cortex\",\"zone_type\":\"nerve_region\",\"criticality\":\"critical\",\"center_x\":0,\"center_y\":0.5,\"center_z\":0.2,\"radius\":0.25}]},"
          "{\"organ_id\":\"liver\",\"coordinate_frame\":\"organ_local_cartesian\",\"units\":\"normalized_units\",\"min_x\":-10,\"max_x\":10,\"min_y\":-10,\"max_y\":10,\"min_z\":-10,\"max_z\":10,\"zones\":[{\"zone_id\":\"hepatic_artery\",\"zone_type\":\"artery\",\"criticality\":\"critical\",\"center_x\":-0.15,\"center_y\":0.25,\"center_z\":0.05,\"radius\":0.18},{\"zone_id\":\"portal_vein\",\"zone_type\":\"major_vessel\",\"criticality\":\"critical\",\"center_x\":0.1,\"center_y\":0.2,\"center_z\":0,\"radius\":0.22}]}"
          "],\"rules\":["
          "{\"rule_id\":\"CR-006\",\"priority\":10,\"condition_type\":\"RISK_THRESHOLD\",\"criticality_match\":\"any\",\"threshold\":0.0,\"outcome\":\"ALLOW\",\"reason_code\":\"SAFE_CORRIDOR_CONFIRMED\",\"guideline_ref\":\"Standard Surgical Protocol\"},"
          "{\"rule_id\":\"CR-005\",\"priority\":5,\"condition_type\":\"RISK_THRESHOLD\",\"criticality_match\":\"any\",\"threshold\":0.85,\"outcome\":\"BLOCK\",\"reason_code\":\"CATASTROPHIC_BASELINE_RISK\",\"guideline_ref\":\"AORN Perioperative Standards\"},"
          "{\"rule_id\":\"CR-004\",\"priority\":4,\"condition_type\":\"NEURAL_PROXIMITY\",\"criticality_match\":\"any\",\"threshold\":1.6,\"outcome\":\"FLAG\",\"reason_code\":\"NEURAL_REGION_PROXIMITY\",\"guideline_ref\":\"AANS Neural Monitoring Protocol\"},"
          "{\"rule_id\":\"CR-003\",\"priority\":3,\"condition_type\":\"ARTERIAL_PROXIMITY\",\"criticality_match\":\"any\",\"threshold\":1.4,\"outcome\":\"FLAG\",\"reason_code\":\"HIGH_RISK_ARTERIAL_PROXIMITY\",\"guideline_ref\":\"ASA Vascular Proximity Alert\"},"
          "{\"rule_id\":\"CR-002\",\"priority\":2,\"condition_type\":\"ZONE_PENETRATION\",\"criticality_match\":\"critical\",\"threshold\":1.0,\"outcome\":\"BLOCK\",\"reason_code\":\"CRITICAL_ZONE_PENETRATION\",\"guideline_ref\":\"WHO Surgical Safety Checklist\"},"
          "{\"rule_id\":\"CR-001\",\"priority\":1,\"condition_type\":\"BOUNDS_VIOLATION\",\"criticality_match\":\"any\",\"threshold\":0.0,\"outcome\":\"BLOCK\",\"reason_code\":\"ORGAN_BOUNDS_VIOLATION\",\"guideline_ref\":\"Coordinate Bounds Invariant\"}"
          "]}", fp);
    fclose(fp);
    TEST_ASSERT(surgisim_policy_bundle_load(p2, &b2) == SURGISIM_OK);
    TEST_ASSERT(strcmp(b1.sha256_hex, b2.sha256_hex) == 0);
    remove(p2);
}

static void test_cross_phase_integration_a_to_h(void) {
    surgisim_runtime_config_t cfg;
    surgisim_policy_bundle_t policy;
    surgisim_safety_engine_t eng;
    surgisim_deadline_tracker_t dt;
    surgisim_watchdog_t wd;
    surgisim_event_ring_t ring;
    surgisim_latency_hist_t hist;
    surgisim_action_proposal_t prop;
    surgisim_safety_decision_t dec;
    surgisim_event_t evt;
    uint64_t now_ns = 0ULL;
    bool met = false;

    /* Test A: Normal operation via centralized config + policy */
    TEST_ASSERT(surgisim_runtime_config_load("qnx/config/qnx_runtime.example.json", &cfg) == SURGISIM_OK);
    TEST_ASSERT(surgisim_policy_bundle_load(cfg.policy_bundle_path, &policy) == SURGISIM_OK);
    TEST_ASSERT(surgisim_safety_engine_init(&eng, &policy, cfg.decision_deadline_ns) == SURGISIM_OK);
    TEST_ASSERT(surgisim_deadline_tracker_init(&dt, cfg.decision_deadline_ns, cfg.consecutive_miss_threshold) == SURGISIM_OK);
    TEST_ASSERT(surgisim_watchdog_init(&wd, cfg.missed_heartbeat_threshold, cfg.recovery_required_checks) == SURGISIM_OK);
    TEST_ASSERT(surgisim_event_ring_init(&ring, cfg.event_ring_capacity) == SURGISIM_OK);
    TEST_ASSERT(surgisim_hist_init(&hist, cfg.histogram_buckets_ns, cfg.histogram_bucket_count) == SURGISIM_OK);

    TEST_ASSERT(surgisim_monotonic_ns(&now_ns) == SURGISIM_OK);
    surgisim_safety_engine_configure_monitor(&eng, cfg.monitor_supervision_required,
        (uint64_t)cfg.watchdog_interval_ms * (uint64_t)cfg.missed_heartbeat_threshold * 1000000ULL);
    surgisim_safety_engine_update_monitor_heartbeat(&eng, true, now_ns);
    TEST_ASSERT(surgisim_watchdog_record_heartbeat(&wd, "qnx_supervisor", 1ULL, now_ns) == SURGISIM_OK);

    memset(&prop, 0, sizeof(prop));
    snprintf(prop.request_id, sizeof(prop.request_id), "%s", "INT-001");
    snprintf(prop.organ_id, sizeof(prop.organ_id), "%s", "liver");
    snprintf(prop.action_type, sizeof(prop.action_type), "%s", "incision");
    snprintf(prop.coordinate_frame, sizeof(prop.coordinate_frame), "%s", "organ_local_cartesian");
    snprintf(prop.policy_version, sizeof(prop.policy_version), "%s", policy.policy_version);
    snprintf(prop.policy_sha256, sizeof(prop.policy_sha256), "%s", policy.sha256_hex);
    prop.x = -5.0; prop.y = -5.0; prop.z = -5.0; prop.patient_baseline_risk = 0.1;

    TEST_ASSERT(surgisim_safety_engine_evaluate(&eng, &prop, 0ULL, &dec) == SURGISIM_OK);
    TEST_ASSERT(dec.outcome == SURGISIM_DECISION_ALLOW && dec.deadline_met);
    TEST_ASSERT(surgisim_deadline_tracker_record(&dt, dec.eval_duration_ns, &met) == SURGISIM_OK && met);
    TEST_ASSERT(surgisim_hist_record(&hist, dec.eval_duration_ns, met) == SURGISIM_OK);

    memset(&evt, 0, sizeof(evt));
    evt.event_type = SURGISIM_EVT_SAFETY_DECISION;
    evt.severity = SURGISIM_SEV_INFO;
    TEST_ASSERT(surgisim_event_ring_push(&ring, &evt) == SURGISIM_OK);

    /* Test B: Unsafe action -> BLOCK + recorded */
    prop.x = 0.1; prop.y = 0.2; prop.z = 0.0;
    TEST_ASSERT(surgisim_safety_engine_evaluate(&eng, &prop, 0ULL, &dec) == SURGISIM_OK);
    TEST_ASSERT(dec.outcome == SURGISIM_DECISION_BLOCK);

    /* Test D: Deadline violation -> BLOCK */
    prop.x = -5.0; prop.y = -5.0; prop.z = -5.0;
    TEST_ASSERT(surgisim_safety_engine_evaluate(&eng, &prop, cfg.decision_deadline_ns + 1000ULL, &dec) == SURGISIM_OK);
    TEST_ASSERT(dec.outcome == SURGISIM_DECISION_BLOCK && !dec.deadline_met);

    /* Test E & H: Watchdog fault latch & controlled recovery */
    for (uint32_t m = 0U; m < cfg.missed_heartbeat_threshold; m++) {
        surgisim_watchdog_record_miss(&wd, "qnx_supervisor", "SIMULATED_MISS");
    }
    TEST_ASSERT(wd.state == SURGISIM_WD_FAULT_LATCHED);
    surgisim_safety_engine_set_fault_inhibit(&eng, true);
    TEST_ASSERT(surgisim_safety_engine_evaluate(&eng, &prop, 0ULL, &dec) == SURGISIM_OK);
    TEST_ASSERT(dec.outcome == SURGISIM_DECISION_BLOCK);

    TEST_ASSERT(surgisim_watchdog_begin_recovery(&wd) == SURGISIM_OK);
    for (uint32_t r = 0U; r < cfg.recovery_required_checks; r++) {
        TEST_ASSERT(surgisim_watchdog_complete_recovery_check(&wd, true) == SURGISIM_OK);
    }
    TEST_ASSERT(wd.state == SURGISIM_WD_HEALTHY);
}

int main(void) {
    test_sha256_nist_vectors();
    test_canonical_sha256_order_invariance();
    test_safety_engine_and_deadlines();
    test_watchdog_state_machine();
    test_telemetry_ring_and_hist();
    test_cross_phase_integration_a_to_h();
    printf("test_safety_and_telemetry: ALL TESTS PASSED (6 suites).\n");
    return 0;
}
