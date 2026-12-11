#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "surgisim/common/time_util.h"
#include "surgisim/config/policy_config.h"
#include "surgisim/supervisor/safety_engine.h"

static int cmp_u64(const void *a, const void *b) {
    const uint64_t ua = *(const uint64_t *)a;
    const uint64_t ub = *(const uint64_t *)b;
    return (ua > ub) - (ua < ub);
}

static double percentile_ms(const uint64_t *sorted, size_t n, double p) {
    if (n == 0) return 0.0;
    double idx = (p / 100.0) * (double)(n - 1);
    size_t lo = (size_t)idx;
    size_t hi = (lo + 1 < n) ? (lo + 1) : lo;
    double frac = idx - (double)lo;
    double val = (double)sorted[lo] + ((double)sorted[hi] - (double)sorted[lo]) * frac;
    return val / 1000000.0;
}

int main(int argc, char **argv) {
    const char *policy_path = (argc > 1) ? argv[1] : "qnx/config/safety_policy.example.json";
    const char *json_out = (argc > 2) ? argv[2] : "benchmarks/results/host/safety_engine_host.json";
    const char *csv_out = (argc > 3) ? argv[3] : "benchmarks/results/host/safety_engine_host.csv";

    const size_t warmup = 200;
    const size_t measured = 2000;

    surgisim_policy_bundle_t bundle;
    if (surgisim_policy_bundle_load(policy_path, &bundle) != SURGISIM_OK) {
        fprintf(stderr, "Failed to load policy: %s\n", policy_path);
        return 1;
    }

    surgisim_safety_engine_t eng;
    if (surgisim_safety_engine_init(&eng, &bundle, 5000000ULL) != SURGISIM_OK) {
        fprintf(stderr, "Failed to init safety engine\n");
        return 1;
    }

    surgisim_action_proposal_t prop;
    memset(&prop, 0, sizeof(prop));
    snprintf(prop.request_id, sizeof(prop.request_id), "BENCH-REQ-001");
    snprintf(prop.organ_id, sizeof(prop.organ_id), "liver");
    snprintf(prop.action_type, sizeof(prop.action_type), "incision");
    snprintf(prop.coordinate_frame, sizeof(prop.coordinate_frame), "organ_local_cartesian");
    snprintf(prop.policy_version, sizeof(prop.policy_version), "%s", bundle.policy_version);
    snprintf(prop.policy_sha256, sizeof(prop.policy_sha256), "%s", bundle.sha256_hex);
    prop.x = 0.1;
    prop.y = 0.2;
    prop.z = 0.0;
    prop.patient_baseline_risk = 0.05;

    surgisim_safety_decision_t dec;
    for (size_t i = 0; i < warmup; ++i) {
        if (surgisim_safety_engine_evaluate(&eng, &prop, 0ULL, &dec) != SURGISIM_OK) {
            fprintf(stderr, "Warmup evaluate failed\n");
            return 1;
        }
    }

    uint64_t *samples = (uint64_t *)calloc(measured, sizeof(uint64_t));
    if (!samples) return 1;

    uint64_t sum_ns = 0;
    for (size_t i = 0; i < measured; ++i) {
        uint64_t t0 = 0, t1 = 0;
        surgisim_monotonic_ns(&t0);
        if (surgisim_safety_engine_evaluate(&eng, &prop, 0ULL, &dec) != SURGISIM_OK) {
            free(samples);
            fprintf(stderr, "Measured evaluate failed\n");
            return 1;
        }
        surgisim_monotonic_ns(&t1);
        samples[i] = (t1 >= t0) ? (t1 - t0) : 0ULL;
        sum_ns += samples[i];
    }

    qsort(samples, measured, sizeof(uint64_t), cmp_u64);
    double mean_ms = ((double)sum_ns / (double)measured) / 1000000.0;
    double min_ms = (double)samples[0] / 1000000.0;
    double p50_ms = percentile_ms(samples, measured, 50.0);
    double p95_ms = percentile_ms(samples, measured, 95.0);
    double p99_ms = percentile_ms(samples, measured, 99.0);
    double max_ms = (double)samples[measured - 1] / 1000000.0;
    double throughput_rps = (sum_ns > 0) ? ((double)measured / ((double)sum_ns / 1e9)) : 0.0;

    FILE *jf = fopen(json_out, "w");
    if (jf) {
        fprintf(jf,
            "{\n"
            "  \"benchmark\": \"host_c11_safety_engine\",\n"
            "  \"target_note\": \"Host C11 preliminary timing only; QNX 8.0 native target BLOCKED\",\n"
            "  \"warmup_iterations\": %zu,\n"
            "  \"sample_count\": %zu,\n"
            "  \"error_count\": 0,\n"
            "  \"min_ms\": %.6f,\n"
            "  \"mean_ms\": %.6f,\n"
            "  \"p50_ms\": %.6f,\n"
            "  \"p95_ms\": %.6f,\n"
            "  \"p99_ms\": %.6f,\n"
            "  \"max_ms\": %.6f,\n"
            "  \"throughput_rps\": %.2f\n"
            "}\n",
            warmup, measured, min_ms, mean_ms, p50_ms, p95_ms, p99_ms, max_ms, throughput_rps);
        fclose(jf);
    }

    FILE *cf = fopen(csv_out, "w");
    if (cf) {
        fprintf(cf, "sample_index,latency_ns,latency_ms\n");
        for (size_t i = 0; i < measured; ++i) {
            fprintf(cf, "%zu,%llu,%.6f\n", i, (unsigned long long)samples[i], (double)samples[i] / 1000000.0);
        }
        fclose(cf);
    }

    printf("HOST_C11_SAFETY_ENGINE samples=%zu min_ms=%.6f p50_ms=%.6f p95_ms=%.6f p99_ms=%.6f max_ms=%.6f rps=%.2f\n",
           measured, min_ms, p50_ms, p95_ms, p99_ms, max_ms, throughput_rps);
    free(samples);
    return 0;
}
