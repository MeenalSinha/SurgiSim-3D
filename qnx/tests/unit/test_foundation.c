#include <stdio.h>
#include <string.h>
#include "test_harness.h"
#include "surgisim/status/status_codes.h"
#include "surgisim/common/lifecycle.h"
#include "surgisim/common/time_util.h"
#include "surgisim/config/json_min.h"
#include "surgisim/config/runtime_config.h"
#include "surgisim/config/policy_config.h"
#include "surgisim/logging/logger.h"

static void write_temp_file(const char *path, const char *content) {
    FILE *fp = fopen(path, "wb");
    TEST_ASSERT(fp != NULL);
    fwrite(content, 1U, strlen(content), fp);
    fclose(fp);
}

static void test_status_strings(void) {
    TEST_ASSERT(strcmp(surgisim_status_str(SURGISIM_OK), "OK") == 0);
    TEST_ASSERT(strcmp(surgisim_status_str(SURGISIM_ERR_CONFIG_MISSING), "ERR_CONFIG_MISSING") == 0);
    TEST_ASSERT(strcmp(surgisim_status_str(SURGISIM_ERR_IPC_TIMEOUT), "ERR_IPC_TIMEOUT") == 0);
    TEST_ASSERT(strcmp(surgisim_status_str((surgisim_status_t)-999), "ERR_UNKNOWN") == 0);
}

static void test_lifecycle_and_time(void) {
    surgisim_lifecycle_t lc;
    uint64_t t1 = 0, t2 = 0;
    char iso[32];
    char small_buf[8];

    TEST_ASSERT(surgisim_lifecycle_init(NULL, SURGISIM_PROC_SUPERVISOR, "sup") == SURGISIM_ERR_INVALID_ARG);
    TEST_ASSERT(surgisim_lifecycle_init(&lc, SURGISIM_PROC_SUPERVISOR, "qnx_supervisor") == SURGISIM_OK);
    TEST_ASSERT(surgisim_lifecycle_should_stop(&lc) == false);
    TEST_ASSERT(surgisim_lifecycle_install_signals(&lc) == SURGISIM_OK);
    surgisim_lifecycle_request_stop(&lc);
    TEST_ASSERT(surgisim_lifecycle_should_stop(&lc) == true);
    surgisim_lifecycle_cleanup(&lc);

    TEST_ASSERT(surgisim_monotonic_ns(&t1) == SURGISIM_OK);
    TEST_ASSERT(surgisim_monotonic_ns(&t2) == SURGISIM_OK);
    TEST_ASSERT(t2 >= t1);
    TEST_ASSERT(surgisim_utc_iso8601(iso, sizeof(iso)) == SURGISIM_OK);
    TEST_ASSERT(strlen(iso) == 20U);
    TEST_ASSERT(surgisim_utc_iso8601(small_buf, sizeof(small_buf)) == SURGISIM_ERR_INVALID_ARG);
}

static void test_json_security_and_edge_cases(void) {
    char buf[1024];
    char val[64];
    uint32_t u32 = 0U;

    /* Duplicate key must be rejected */
    write_temp_file("t_dup.json", "{\"a\":1,\"a\":2}\n");
    TEST_ASSERT(surgisim_json_read_file("t_dup.json", buf, sizeof(buf), NULL) == SURGISIM_ERR_CONFIG_INVALID);
    remove("t_dup.json");

    /* Trailing garbage after root '}' must be rejected */
    write_temp_file("t_trail.json", "{\"a\":1} garbage\n");
    TEST_ASSERT(surgisim_json_read_file("t_trail.json", buf, sizeof(buf), NULL) == SURGISIM_ERR_CONFIG_PARSE);
    remove("t_trail.json");

    /* Unterminated string must be rejected */
    write_temp_file("t_unterm.json", "{\"a\":\"hello}\n");
    TEST_ASSERT(surgisim_json_read_file("t_unterm.json", buf, sizeof(buf), NULL) == SURGISIM_ERR_CONFIG_PARSE);
    remove("t_unterm.json");

    /* Key inside string value must NOT match top-level key */
    write_temp_file("t_nested_str.json", "{\"notes\":\"\\\"environment\\\":\\\"prod\\\"\",\"real\":\"ok\"}\n");
    TEST_ASSERT(surgisim_json_read_file("t_nested_str.json", buf, sizeof(buf), NULL) == SURGISIM_OK);
    TEST_ASSERT(surgisim_json_get_string(buf, "environment", val, sizeof(val)) == SURGISIM_ERR_CONFIG_MISSING);
    TEST_ASSERT(surgisim_json_get_string(buf, "real", val, sizeof(val)) == SURGISIM_OK);
    TEST_ASSERT(strcmp(val, "ok") == 0);
    remove("t_nested_str.json");

    /* Negative number and float rejected for uint32 */
    write_temp_file("t_nums.json", "{\"neg\":-5,\"flt\":1.5}\n");
    TEST_ASSERT(surgisim_json_read_file("t_nums.json", buf, sizeof(buf), NULL) == SURGISIM_OK);
    TEST_ASSERT(surgisim_json_get_uint32(buf, "neg", &u32) == SURGISIM_ERR_CONFIG_INVALID);
    TEST_ASSERT(surgisim_json_get_uint32(buf, "flt", &u32) == SURGISIM_ERR_CONFIG_INVALID);
    remove("t_nums.json");
}

static void test_runtime_config_valid_and_invalid(void) {
    surgisim_runtime_config_t cfg;
    char resolved[SURGISIM_MAX_PATH_LEN];
    char *argv_missing[] = { "prog", "--config" };
    char *argv_dup[] = { "prog", "--config", "a.json", "--config", "b.json" };

    TEST_ASSERT(surgisim_runtime_config_resolve_path(2, argv_missing, resolved, sizeof(resolved)) == SURGISIM_ERR_CONFIG_INVALID);
    TEST_ASSERT(surgisim_runtime_config_resolve_path(5, argv_dup, resolved, sizeof(resolved)) == SURGISIM_ERR_CONFIG_INVALID);

    write_temp_file("test_cfg_valid.json",
        "{\n"
        "  \"environment\": \"test\",\n"
        "  \"target_arch\": \"x86_64\",\n"
        "  \"supervisor_service_name\": \"surgisim/sup\",\n"
        "  \"gateway_service_name\": \"surgisim/gw\",\n"
        "  \"monitor_service_name\": \"surgisim/mon\",\n"
        "  \"policy_bundle_path\": \"policy.json\",\n"
        "  \"log_level\": \"INFO\",\n"
        "  \"max_message_bytes\": 4096,\n"
        "  \"ipc_timeout_ms\": 200,\n"
        "  \"gateway_priority\": 15,\n"
        "  \"supervisor_priority\": 20,\n"
        "  \"monitor_priority\": 25,\n"
        "  \"decision_deadline_ns\": 5000000,\n"
        "  \"consecutive_miss_threshold\": 3,\n"
        "  \"watchdog_interval_ms\": 500,\n"
        "  \"missed_heartbeat_threshold\": 3,\n"
        "  \"recovery_required_checks\": 2,\n"
        "  \"monitor_supervision_required\": true,\n"
        "  \"allow_ipc_shutdown\": false,\n"
        "  \"event_ring_capacity\": 128,\n"
        "  \"histogram_buckets_ns\": [100000, 500000, 1000000],\n"
        "  \"tcp_listen_host\": \"127.0.0.1\",\n"
        "  \"tcp_listen_port\": 9400,\n"
        "  \"hmac_key_env_var\": \"QNX_IPC_HMAC_KEY\"\n"
        "}\n"
    );
    TEST_ASSERT(surgisim_runtime_config_load("test_cfg_valid.json", &cfg) == SURGISIM_OK);
    TEST_ASSERT(strcmp(cfg.environment, "test") == 0);
    TEST_ASSERT(cfg.max_message_bytes == 4096U);
    TEST_ASSERT(cfg.consecutive_miss_threshold == 3U);
    TEST_ASSERT(cfg.event_ring_capacity == 128U);
    TEST_ASSERT(cfg.histogram_bucket_count == 3U);
    TEST_ASSERT(cfg.monitor_supervision_required == true);
    TEST_ASSERT(cfg.allow_ipc_shutdown == false);

    /* Verify actual qnx_runtime.example.json loads cleanly (P58-003) */
    TEST_ASSERT(surgisim_runtime_config_load("qnx/config/qnx_runtime.example.json", &cfg) == SURGISIM_OK);
    TEST_ASSERT(cfg.histogram_bucket_count == 5U);
    TEST_ASSERT(cfg.allow_ipc_shutdown == false);

    /* Non-ascending histogram buckets must be rejected */
    write_temp_file("test_cfg_badhist.json",
        "{\n"
        "  \"environment\": \"test\",\"target_arch\": \"x86_64\",\n"
        "  \"supervisor_service_name\": \"s\",\"gateway_service_name\": \"g\",\"monitor_service_name\": \"m\",\n"
        "  \"policy_bundle_path\": \"p.json\",\"log_level\": \"INFO\",\n"
        "  \"max_message_bytes\": 4096,\"ipc_timeout_ms\": 200,\n"
        "  \"gateway_priority\": 15,\"supervisor_priority\": 20,\"monitor_priority\": 25,\n"
        "  \"decision_deadline_ns\": 5000000,\"consecutive_miss_threshold\": 3,\n"
        "  \"watchdog_interval_ms\": 500,\"missed_heartbeat_threshold\": 3,\"recovery_required_checks\": 2,\n"
        "  \"monitor_supervision_required\": true,\"allow_ipc_shutdown\": false,\"event_ring_capacity\": 128,\n"
        "  \"histogram_buckets_ns\": [500000, 100000],\n"
        "  \"tcp_listen_host\": \"127.0.0.1\",\"tcp_listen_port\": 9400,\"hmac_key_env_var\": \"QNX_IPC_HMAC_KEY\"\n"
        "}\n"
    );
    TEST_ASSERT(surgisim_runtime_config_load("test_cfg_badhist.json", &cfg) == SURGISIM_ERR_CONFIG_INVALID);
    remove("test_cfg_badhist.json");

    /* Reject .. path traversal in policy_bundle_path */
    write_temp_file("test_cfg_trav.json",
        "{\n"
        "  \"environment\": \"test\",\n"
        "  \"target_arch\": \"x86_64\",\n"
        "  \"supervisor_service_name\": \"surgisim/sup\",\n"
        "  \"gateway_service_name\": \"surgisim/gw\",\n"
        "  \"monitor_service_name\": \"surgisim/mon\",\n"
        "  \"policy_bundle_path\": \"../etc/passwd\",\n"
        "  \"log_level\": \"INFO\",\n"
        "  \"max_message_bytes\": 4096,\n"
        "  \"ipc_timeout_ms\": 200,\n"
        "  \"gateway_priority\": 15,\n"
        "  \"supervisor_priority\": 20,\n"
        "  \"monitor_priority\": 25,\n"
        "  \"decision_deadline_ns\": 5000000,\n"
        "  \"watchdog_interval_ms\": 500\n"
        "}\n"
    );
    TEST_ASSERT(surgisim_runtime_config_load("test_cfg_trav.json", &cfg) == SURGISIM_ERR_CONFIG_INVALID);
    TEST_ASSERT(surgisim_runtime_config_load("does_not_exist_123.json", &cfg) == SURGISIM_ERR_CONFIG_MISSING);

    remove("test_cfg_valid.json");
    remove("test_cfg_trav.json");
}

static void test_policy_meta_validation(void) {
    surgisim_policy_meta_t meta;
    surgisim_status_t st;

    st = surgisim_policy_meta_load("qnx/config/safety_policy.example.json", &meta);
    if (st != SURGISIM_OK) {
        fprintf(stderr, "policy_meta_load failed with status=%s (%d)\n", surgisim_status_str(st), (int)st);
    }
    TEST_ASSERT(st == SURGISIM_OK);
    TEST_ASSERT(meta.major_version == 1U);
    TEST_ASSERT(meta.rule_count == 6U);
    TEST_ASSERT(strlen(meta.fingerprint_hex) == 64U);

    write_temp_file("test_pol_badver.json", "{\"schema_version\":1,\"policy_id\":\"P\",\"policy_version\":\"2.0.0\",\"unmatched_outcome\":\"BLOCK\",\"organs\":[],\"rules\":[]}\n");
    TEST_ASSERT(surgisim_policy_meta_load("test_pol_badver.json", &meta) == SURGISIM_ERR_POLICY_INVALID);

    write_temp_file("test_pol_badsemver.json", "{\"schema_version\":1,\"policy_id\":\"P\",\"policy_version\":\"1.abc\",\"unmatched_outcome\":\"BLOCK\",\"organs\":[],\"rules\":[]}\n");
    TEST_ASSERT(surgisim_policy_meta_load("test_pol_badsemver.json", &meta) == SURGISIM_ERR_POLICY_INVALID);
    remove("test_pol_badsemver.json");

    write_temp_file("test_pol_allow_unmatched.json", "{\"schema_version\":1,\"policy_id\":\"P\",\"policy_version\":\"1.0.0\",\"unmatched_outcome\":\"ALLOW\",\"organs\":[],\"rules\":[]}\n");
    TEST_ASSERT(surgisim_policy_meta_load("test_pol_allow_unmatched.json", &meta) == SURGISIM_ERR_POLICY_INVALID);

    TEST_ASSERT(surgisim_policy_meta_load("missing_policy.json", &meta) == SURGISIM_ERR_POLICY_MISSING);

    remove("test_pol_badver.json");
    remove("test_pol_allow_unmatched.json");
}

int main(void) {
    TEST_ASSERT(surgisim_logger_init("test_foundation", SURGISIM_LOG_WARN) == SURGISIM_OK);
    test_status_strings();
    test_lifecycle_and_time();
    test_json_security_and_edge_cases();
    test_runtime_config_valid_and_invalid();
    test_policy_meta_validation();
    printf("test_foundation: ALL TESTS PASSED (5 suites).\n");
    return 0;
}
