#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "surgisim/common/lifecycle.h"
#include "surgisim/common/time_util.h"
#include "surgisim/config/runtime_config.h"
#include "surgisim/ipc/qnx_ipc.h"
#include "surgisim/logging/logger.h"
#include "surgisim/monitor/watchdog.h"
#include "surgisim/protocol/ipc_messages.h"
#include "surgisim/rt/scheduler.h"
#include "surgisim/telemetry/telemetry.h"

#ifdef __QNX__
#include <signal.h>
#include <sys/neutrino.h>
#include <time.h>
#define SURGISIM_WD_PULSE_CODE (_PULSE_CODE_MINAVAIL + 1)
#endif

int main(int argc, char **argv) {
    char cfg_path[SURGISIM_MAX_PATH_LEN];
    surgisim_runtime_config_t cfg;
    surgisim_lifecycle_t lc;
    surgisim_sched_status_t sched_status;
    surgisim_watchdog_t wd;
    surgisim_event_ring_t ring;
    surgisim_ipc_client_t cli;
    surgisim_ipc_envelope_t req, resp;
    surgisim_status_t st;
    uint32_t plen;
    uint64_t hb_seq = 1ULL, now_ns = 0ULL;

    st = surgisim_runtime_config_resolve_path(argc, argv, cfg_path, sizeof(cfg_path));
    if (st != SURGISIM_OK) {
        fprintf(stderr, "qnx_monitor: config path missing (%s)\n", surgisim_status_str(st));
        return EXIT_FAILURE;
    }
    st = surgisim_runtime_config_load(cfg_path, &cfg);
    if (st != SURGISIM_OK) {
        fprintf(stderr, "qnx_monitor: config load failed (%s)\n", surgisim_status_str(st));
        return EXIT_FAILURE;
    }
    (void)surgisim_logger_init("qnx_monitor", cfg.log_level);

    if (surgisim_watchdog_init(&wd, cfg.missed_heartbeat_threshold, cfg.recovery_required_checks) != SURGISIM_OK ||
        surgisim_event_ring_init(&ring, cfg.event_ring_capacity) != SURGISIM_OK ||
        surgisim_lifecycle_init(&lc, SURGISIM_PROC_MONITOR, "qnx_monitor") != SURGISIM_OK ||
        surgisim_lifecycle_install_signals(&lc) != SURGISIM_OK) {
        return EXIT_FAILURE;
    }

    st = surgisim_rt_apply_scheduling((int)cfg.monitor_priority, &sched_status);
    if (st != SURGISIM_OK) {
        surgisim_log_event(SURGISIM_LOG_WARN, "sched", NULL, st, "Monitor SCHED_FIFO not active");
    }

    st = surgisim_ipc_client_connect(&cli, cfg.supervisor_service_name);
    if (st != SURGISIM_OK) {
        surgisim_watchdog_record_miss(&wd, "qnx_supervisor", "SUPERVISOR_UNAVAILABLE");
        surgisim_log_event(SURGISIM_LOG_ERROR, "watchdog", NULL, st, "Supervisor unavailable during monitor startup");
        surgisim_lifecycle_cleanup(&lc);
        return EXIT_FAILURE;
    }

    /* Initial bounded health probe */
    memset(&req, 0, sizeof(req));
    plen = (uint32_t)(sizeof(surgisim_ipc_health_req_t) - sizeof(surgisim_ipc_header_t));
    surgisim_ipc_init_header(&req.header, SURGISIM_MSG_HEALTH_REQUEST, plen, 1U, 2001ULL);
    snprintf(req.health_req.requester_name, sizeof(req.health_req.requester_name), "%s", "qnx_monitor");

    st = surgisim_ipc_client_send_recv(&cli, &req, sizeof(surgisim_ipc_health_req_t), &resp, cfg.max_message_bytes, cfg.ipc_timeout_ms);
    (void)surgisim_monotonic_ns(&now_ns);
    if (st != SURGISIM_OK || resp.header.msg_type != SURGISIM_MSG_HEALTH_RESPONSE || resp.health_resp.ready == 0U) {
        surgisim_watchdog_record_miss(&wd, "qnx_supervisor", "HEALTH_PROBE_FAILED");
        surgisim_log_event(SURGISIM_LOG_ERROR, "watchdog", "2001", st, "Supervisor health query failed");
        surgisim_ipc_client_close(&cli);
        surgisim_lifecycle_cleanup(&lc);
        return EXIT_FAILURE;
    }
    (void)surgisim_watchdog_record_heartbeat(&wd, "qnx_supervisor", hb_seq++, now_ns);
    surgisim_log_event(SURGISIM_LOG_INFO, "watchdog", "2001", SURGISIM_OK, "qnx_monitor confirmed supervisor HEALTHY");

#ifdef __QNX__
    {
        int chid = ChannelCreate(0);
        if (chid != -1) {
            int pulse_coid = ConnectAttach(0, 0, chid, _NTO_SIDE_CHANNEL, 0);
            struct sigevent ev;
            timer_t tid;
            struct itimerspec it;
            if (pulse_coid != -1) {
                SIGEV_PULSE_INIT(&ev, pulse_coid, (short)cfg.monitor_priority, SURGISIM_WD_PULSE_CODE, 0);
                if (timer_create(CLOCK_MONOTONIC, &ev, &tid) == 0) {
                    it.it_value.tv_sec = (time_t)(cfg.watchdog_interval_ms / 1000U);
                    it.it_value.tv_nsec = (long)((cfg.watchdog_interval_ms % 1000U) * 1000000UL);
                    it.it_interval = it.it_value;
                    if (timer_settime(tid, 0, &it, NULL) == 0) {
                        struct _pulse pulse;
                        uint32_t seq = 2U;
                        while (!surgisim_lifecycle_should_stop(&lc)) {
                            int rcvid = MsgReceivePulse(chid, &pulse, sizeof(pulse), NULL);
                            if (rcvid == -1) break;
                            if (pulse.code == SURGISIM_WD_PULSE_CODE) {
                                surgisim_ipc_init_header(&req.header, SURGISIM_MSG_HEALTH_REQUEST, plen, seq++, 2000ULL + seq);
                                st = surgisim_ipc_client_send_recv(&cli, &req, sizeof(surgisim_ipc_health_req_t), &resp, cfg.max_message_bytes, cfg.ipc_timeout_ms);
                                (void)surgisim_monotonic_ns(&now_ns);
                                if (st == SURGISIM_OK && resp.header.msg_type == SURGISIM_MSG_HEALTH_RESPONSE && resp.health_resp.ready == 1U) {
                                    (void)surgisim_watchdog_record_heartbeat(&wd, "qnx_supervisor", hb_seq++, now_ns);
                                } else {
                                    surgisim_watchdog_record_miss(&wd, "qnx_supervisor", "WATCHDOG_PULSE_TIMEOUT_OR_FAULT");
                                    if (!surgisim_watchdog_allows_operation(&wd)) {
                                        surgisim_ipc_envelope_t inh_req, inh_resp;
                                        uint32_t inh_plen = (uint32_t)(sizeof(surgisim_ipc_fault_inhibit_t) - sizeof(surgisim_ipc_header_t));
                                        surgisim_log_event(SURGISIM_LOG_CRITICAL, "watchdog", NULL, SURGISIM_ERR_NOT_READY, wd.fault_reason);
                                        memset(&inh_req, 0, sizeof(inh_req));
                                        surgisim_ipc_init_header(&inh_req.header, SURGISIM_MSG_FAULT_INHIBIT, inh_plen, seq++, 2000ULL + seq);
                                        snprintf(inh_req.fault_inhibit.sender_name, sizeof(inh_req.fault_inhibit.sender_name), "%s", "qnx_monitor");
                                        inh_req.fault_inhibit.inhibit = 1U;
                                        snprintf(inh_req.fault_inhibit.reason_code, sizeof(inh_req.fault_inhibit.reason_code), "%s", wd.fault_reason);
                                        (void)surgisim_ipc_client_send_recv(&cli, &inh_req, sizeof(surgisim_ipc_fault_inhibit_t), &inh_resp, cfg.max_message_bytes, cfg.ipc_timeout_ms);
                                    }
                                }
                            }
                        }
                    }
                    timer_delete(tid);
                }
                ConnectDetach(pulse_coid);
            }
            ChannelDestroy(chid);
        }
    }
#endif

    surgisim_ipc_client_close(&cli);
    surgisim_lifecycle_cleanup(&lc);
    return EXIT_SUCCESS;
}
