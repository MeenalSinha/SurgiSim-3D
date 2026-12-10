#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "surgisim/status/status_codes.h"
#include "surgisim/common/lifecycle.h"
#include "surgisim/common/time_util.h"
#include "surgisim/config/runtime_config.h"
#include "surgisim/config/policy_config.h"
#include "surgisim/logging/logger.h"

static void write_temp_file(const char *path, const char *content) {
    FILE *fp = fopen(path, "wb");
    assert(fp != NULL);
    fwrite(content, 1U, strlen(content), fp);
    fclose(fp);
}

static void test_status_strings(void) {
    assert(strcmp(surgisim_status_str(SURGISIM_OK), "OK") == 0);
    assert(strcmp(surgisim_status_str(SURGISIM_ERR_CONFIG_MISSING), "ERR_CONFIG_MISSING") == 0);
    assert(strcmp(surgisim_status_str(SURGISIM_ERR_IPC_TIMEOUT), "ERR_IPC_TIMEOUT") == 0);
}

static void test_lifecycle_and_time(void) {
    surgisim_lifecycle_t lc;
    uint64_t t1 = 0, t2 = 0;
    char iso[32];

    assert(surgisim_lifecycle_init(NULL, SURGISIM_PROC_SUPERVISOR, "sup") == SURGISIM_ERR_INVALID_ARG);
    assert(surgisim_lifecycle_init(&lc, SURGISIM_PROC_SUPERVISOR, "qnx_supervisor") == SURGISIM_OK);
    assert(surgisim_lifecycle_should_stop(&lc) == false);
    assert(surgisim_lifecycle_install_signals(&lc) == SURGISIM_OK);
    surgisim_lifecycle_request_stop(&lc);
    assert(surgisim_lifecycle_should_stop(&lc) == true);
    surgisim_lifecycle_cleanup(&lc);

    assert(surgisim_monotonic_ns(&t1) == SURGISIM_OK);
    assert(surgisim_monotonic_ns(&t2) == SURGISIM_OK);
    assert(t2 >= t1);
    assert(surgisim_utc_iso8601(iso, sizeof(iso)) == SURGISIM_OK);
    assert(strlen(iso) == 20U);
}

static void test_runtime_config_valid_and_invalid(void) {
    surgisim_runtime_config_t cfg;
    const char *valid_path = "test_cfg_valid.json";
    const char *bad_prio_path = "test_cfg_bad_prio.json";
    const char *missing_field_path = "test_cfg_missing.json";

    write_temp_file(valid_path,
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
        "  \"watchdog_interval_ms\": 500\n"
        "}\n"
    );

    assert(surgisim_runtime_config_load(valid_path, &cfg) == SURGISIM_OK);
    assert(strcmp(cfg.environment, "test") == 0);
    assert(cfg.max_message_bytes == 4096U);
    assert(cfg.supervisor_priority == 20U);

    /* Invalid priority ordering: monitor_priority <= supervisor_priority */
    write_temp_file(bad_prio_path,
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
        "  \"supervisor_priority\": 25,\n"
        "  \"monitor_priority\": 20,\n"
        "  \"decision_deadline_ns\": 5000000,\n"
        "  \"watchdog_interval_ms\": 500\n"
        "}\n"
    );
    assert(surgisim_runtime_config_load(bad_prio_path, &cfg) == SURGISIM_ERR_CONFIG_INVALID);

    /* Missing mandatory field */
    write_temp_file(missing_field_path, "{\"environment\":\"test\"}\n");
    assert(surgisim_runtime_config_load(missing_field_path, &cfg) == SURGISIM_ERR_CONFIG_MISSING);

    /* Non-existent file */
    assert(surgisim_runtime_config_load("does_not_exist_123.json", &cfg) == SURGISIM_ERR_CONFIG_MISSING);

    remove(valid_path);
    remove(bad_prio_path);
    remove(missing_field_path);
}

static void test_policy_meta_validation(void) {
    surgisim_policy_meta_t meta;
    const char *ok_pol = "test_pol_ok.json";
    const char *bad_ver = "test_pol_badver.json";
    const char *zero_rules = "test_pol_zero.json";

    write_temp_file(ok_pol, "{\"policy_version\":\"1.0.0\",\"rule_count\":7}\n");
    assert(surgisim_policy_meta_load(ok_pol, &meta) == SURGISIM_OK);
    assert(meta.major_version == 1U);
    assert(meta.rule_count == 7U);
    assert(strlen(meta.fingerprint_hex) == 16U);

    write_temp_file(bad_ver, "{\"policy_version\":\"2.0.0\",\"rule_count\":7}\n");
    assert(surgisim_policy_meta_load(bad_ver, &meta) == SURGISIM_ERR_POLICY_INVALID);

    write_temp_file(zero_rules, "{\"policy_version\":\"1.0.0\",\"rule_count\":0}\n");
    assert(surgisim_policy_meta_load(zero_rules, &meta) == SURGISIM_ERR_POLICY_INVALID);

    assert(surgisim_policy_meta_load("missing_policy.json", &meta) == SURGISIM_ERR_POLICY_MISSING);

    remove(ok_pol);
    remove(bad_ver);
    remove(zero_rules);
}

int main(void) {
    assert(surgisim_logger_init("test_foundation", SURGISIM_LOG_WARN) == SURGISIM_OK);
    test_status_strings();
    test_lifecycle_and_time();
    test_runtime_config_valid_and_invalid();
    test_policy_meta_validation();
    printf("test_foundation: ALL TESTS PASSED (4 suites).\n");
    return 0;
}
