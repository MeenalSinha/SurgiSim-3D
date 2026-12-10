#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef __QNX__
#include <unistd.h>
#endif
#include "surgisim/common/lifecycle.h"
#include "surgisim/common/time_util.h"
#include "surgisim/config/policy_config.h"
#include "surgisim/config/runtime_config.h"
#include "surgisim/ipc/qnx_ipc.h"
#include "surgisim/logging/logger.h"
#include "surgisim/protocol/ipc_messages.h"
#include "surgisim/rt/scheduler.h"
#include "surgisim/supervisor/safety_engine.h"
#include "surgisim/telemetry/telemetry.h"

static void push_evt(
    surgisim_event_ring_t *ring,
    surgisim_event_type_t type,
    surgisim_event_severity_t sev,
    const char *corr_id,
    const char *reason,
    const char *rule_id,
    const char *pol_ver,
    uint64_t duration_ns
) {
    surgisim_event_t evt;
    memset(&evt, 0, sizeof(evt));
    evt.event_type = type;
    evt.severity = sev;
    snprintf(evt.process_name, sizeof(evt.process_name), "%s", "qnx_supervisor");
    (void)surgisim_monotonic_ns(&evt.timestamp_ns);
    if (corr_id != NULL) snprintf(evt.correlation_id, sizeof(evt.correlation_id), "%s", corr_id);
    if (reason != NULL)  snprintf(evt.reason_code, sizeof(evt.reason_code), "%s", reason);
    if (rule_id != NULL) snprintf(evt.rule_id, sizeof(evt.rule_id), "%s", rule_id);
    if (pol_ver != NULL) snprintf(evt.policy_version, sizeof(evt.policy_version), "%s", pol_ver);
    evt.duration_ns = duration_ns;
    (void)surgisim_event_ring_push(ring, &evt);
}

int main(int argc, char **argv) {
    char cfg_path[SURGISIM_MAX_PATH_LEN];
    surgisim_runtime_config_t cfg;
    surgisim_policy_bundle_t policy;
    surgisim_safety_engine_t engine;
    surgisim_deadline_tracker_t deadline_tracker;
    surgisim_sched_status_t sched_status;
    surgisim_event_ring_t event_ring;
    surgisim_latency_hist_t hist;
    surgisim_metrics_snapshot_t metrics;
    surgisim_lifecycle_t lc;
    surgisim_ipc_server_t srv;
    surgisim_status_t st;
    uint64_t start_ns = 0ULL;
    uint64_t monitor_timeout_ns;

    memset(&metrics, 0, sizeof(metrics));
    st = surgisim_runtime_config_resolve_path(argc, argv, cfg_path, sizeof(cfg_path));
    if (st != SURGISIM_OK) {
        fprintf(stderr, "qnx_supervisor: config path missing (%s)\n", surgisim_status_str(st));
        return EXIT_FAILURE;
    }
    st = surgisim_runtime_config_load(cfg_path, &cfg);
    if (st != SURGISIM_OK) {
        fprintf(stderr, "qnx_supervisor: config load failed (%s)\n", surgisim_status_str(st));
        return EXIT_FAILURE;
    }
    (void)surgisim_logger_init("qnx_supervisor", cfg.log_level);

    st = surgisim_policy_bundle_load(cfg.policy_bundle_path, &policy);
    if (st != SURGISIM_OK) {
        surgisim_log_event(SURGISIM_LOG_CRITICAL, "policy", NULL, st, "Safety policy bundle validation failed");
        return EXIT_FAILURE;
    }
    if (surgisim_safety_engine_init(&engine, &policy, cfg.decision_deadline_ns) != SURGISIM_OK ||
        surgisim_deadline_tracker_init(&deadline_tracker, cfg.decision_deadline_ns, cfg.consecutive_miss_threshold) != SURGISIM_OK ||
        surgisim_event_ring_init(&event_ring, cfg.event_ring_capacity) != SURGISIM_OK ||
        surgisim_hist_init(&hist, cfg.histogram_buckets_ns, cfg.histogram_bucket_count) != SURGISIM_OK) {
        surgisim_log_event(SURGISIM_LOG_CRITICAL, "init", NULL, SURGISIM_ERR_INVALID_ARG, "Subsystem init failed");
        return EXIT_FAILURE;
    }
    monitor_timeout_ns = (uint64_t)cfg.watchdog_interval_ms * (uint64_t)cfg.missed_heartbeat_threshold * 1000000ULL;
    surgisim_safety_engine_configure_monitor(&engine, cfg.monitor_supervision_required, monitor_timeout_ns);

    st = surgisim_rt_apply_scheduling((int)cfg.supervisor_priority, &sched_status);
    if (st != SURGISIM_OK) {
        surgisim_log_event(SURGISIM_LOG_WARN, "sched", NULL, st, "Real-time SCHED_FIFO not active");
        push_evt(&event_ring, SURGISIM_EVT_SCHEDULING_FAILURE, SURGISIM_SEV_WARN, NULL, "SCHED_NOT_ACTIVE", NULL, policy.policy_version, 0ULL);
    } else {
        push_evt(&event_ring, SURGISIM_EVT_SCHEDULING_APPLIED, SURGISIM_SEV_INFO, NULL, "SCHED_FIFO_ACTIVE", NULL, policy.policy_version, 0ULL);
    }

    if (surgisim_lifecycle_init(&lc, SURGISIM_PROC_SUPERVISOR, "qnx_supervisor") != SURGISIM_OK ||
        surgisim_lifecycle_install_signals(&lc) != SURGISIM_OK) {
        return EXIT_FAILURE;
    }

    (void)surgisim_monotonic_ns(&start_ns);
    st = surgisim_ipc_server_open(&srv, cfg.supervisor_service_name);
    if (st != SURGISIM_OK) {
        surgisim_log_event(SURGISIM_LOG_CRITICAL, "ipc", NULL, st, "Failed to open supervisor IPC channel");
        surgisim_lifecycle_cleanup(&lc);
        return EXIT_FAILURE;
    }

    push_evt(&event_ring, SURGISIM_EVT_PROCESS_READY, SURGISIM_SEV_INFO, NULL, "SUPERVISOR_READY", NULL, policy.policy_version, 0ULL);
    surgisim_log_event(SURGISIM_LOG_INFO, "startup", NULL, SURGISIM_OK, "qnx_supervisor ready");

    while (!surgisim_lifecycle_should_stop(&lc)) {
        surgisim_ipc_envelope_t req, resp;
        int rcvid = -1;
        uint64_t now_ns = 0ULL;

        st = surgisim_ipc_server_receive(&srv, &req, cfg.max_message_bytes, &rcvid);
        if (st == SURGISIM_ERR_SHUTDOWN) break;
        if (st != SURGISIM_OK) {
            push_evt(&event_ring, SURGISIM_EVT_IPC_ERROR, SURGISIM_SEV_WARN, NULL, "IPC_RECV_INVALID", NULL, policy.policy_version, 0ULL);
            continue;
        }

        (void)surgisim_monotonic_ns(&now_ns);
        memset(&resp, 0, sizeof(resp));

        if (req.header.msg_type == SURGISIM_MSG_PING) {
            uint32_t plen = (uint32_t)(sizeof(surgisim_ipc_pong_t) - sizeof(surgisim_ipc_header_t));
            surgisim_ipc_init_header(&resp.header, SURGISIM_MSG_PONG, plen, req.header.sequence_num, req.header.correlation_id);
            snprintf(resp.pong.responder_name, sizeof(resp.pong.responder_name), "%s", "qnx_supervisor");
            resp.pong.timestamp_ns = now_ns;
            resp.pong.proc_state = engine.fault_inhibited ? SURGISIM_STATE_FAULTED : SURGISIM_STATE_READY;
            st = surgisim_ipc_server_reply(rcvid, 0, &resp, sizeof(surgisim_ipc_pong_t));
        } else if (req.header.msg_type == SURGISIM_MSG_HEALTH_REQUEST) {
            uint32_t plen = (uint32_t)(sizeof(surgisim_ipc_health_resp_t) - sizeof(surgisim_ipc_header_t));
            if (strcmp(req.health_req.requester_name, "qnx_monitor") == 0) {
                surgisim_safety_engine_update_monitor_heartbeat(&engine, true, now_ns);
            }
            surgisim_ipc_init_header(&resp.header, SURGISIM_MSG_HEALTH_RESPONSE, plen, req.header.sequence_num, req.header.correlation_id);
            snprintf(resp.health_resp.service_name, sizeof(resp.health_resp.service_name), "%s", cfg.supervisor_service_name);
            snprintf(resp.health_resp.policy_version, sizeof(resp.health_resp.policy_version), "%s", policy.policy_version);
            snprintf(resp.health_resp.policy_sha256, sizeof(resp.health_resp.policy_sha256), "%s", policy.sha256_hex);
            resp.health_resp.proc_state = engine.fault_inhibited ? SURGISIM_STATE_FAULTED : SURGISIM_STATE_READY;
            resp.health_resp.ready = engine.fault_inhibited ? 0U : 1U;
            resp.health_resp.rt_active = sched_status.rt_active ? 1U : 0U;
            resp.health_resp.fault_inhibited = engine.fault_inhibited ? 1U : 0U;
            resp.health_resp.uptime_ns = (now_ns >= start_ns) ? (now_ns - start_ns) : 0ULL;
            resp.health_resp.requests_handled = metrics.total_requests;
            st = surgisim_ipc_server_reply(rcvid, 0, &resp, sizeof(surgisim_ipc_health_resp_t));
        } else if (req.header.msg_type == SURGISIM_MSG_ACTION_PROPOSAL) {
            surgisim_safety_decision_t dec;
            surgisim_status_t eval_st = surgisim_safety_engine_evaluate(&engine, &req.action_proposal.proposal, 0ULL, &dec);
            bool met = true;
            uint32_t plen = (uint32_t)(sizeof(surgisim_ipc_safety_decision_t) - sizeof(surgisim_ipc_header_t));

            metrics.total_requests++;
            if (eval_st != SURGISIM_OK) {
                metrics.rejected_count++;
                push_evt(&event_ring, SURGISIM_EVT_INVALID_ACTION_REJECTED, SURGISIM_SEV_WARN, dec.request_id, dec.primary_reason_code, NULL, policy.policy_version, dec.eval_duration_ns);
            } else {
                if (strcmp(dec.primary_reason_code, "FAULT_LATCHED_INHIBIT") != 0 &&
                    strcmp(dec.primary_reason_code, "MONITOR_UNAVAILABLE_FAIL_CLOSED") != 0) {
                    (void)surgisim_deadline_tracker_record(&deadline_tracker, dec.eval_duration_ns, &met);
                    (void)surgisim_hist_record(&hist, dec.eval_duration_ns, met);
                    metrics.deadline_misses = deadline_tracker.deadline_misses;
                    metrics.max_duration_ns = deadline_tracker.max_duration_ns;
                }
                if (dec.outcome == SURGISIM_DECISION_ALLOW) metrics.allow_count++;
                else if (dec.outcome == SURGISIM_DECISION_FLAG) metrics.flag_count++;
                else metrics.block_count++;
                if (deadline_tracker.miss_threshold_exceeded) {
                    surgisim_safety_engine_set_fault_inhibit(&engine, true);
                    push_evt(&event_ring, SURGISIM_EVT_FAULT_LATCHED, SURGISIM_SEV_CRITICAL, dec.request_id, "CONSECUTIVE_DEADLINE_MISSES", NULL, policy.policy_version, dec.eval_duration_ns);
                }
                push_evt(&event_ring,
                    (dec.outcome == SURGISIM_DECISION_BLOCK) ? SURGISIM_EVT_ACTION_BLOCKED : SURGISIM_EVT_SAFETY_DECISION,
                    (dec.outcome == SURGISIM_DECISION_BLOCK) ? SURGISIM_SEV_WARN : SURGISIM_SEV_INFO,
                    dec.request_id, dec.primary_reason_code,
                    (dec.triggered_count > 0U) ? dec.triggered_rule_ids[0] : NULL,
                    policy.policy_version, dec.eval_duration_ns);
            }
            surgisim_ipc_init_header(&resp.header, SURGISIM_MSG_SAFETY_DECISION, plen, req.header.sequence_num, req.header.correlation_id);
            resp.safety_decision.decision = dec;
            resp.safety_decision.supervisor_state = engine.fault_inhibited ? SURGISIM_STATE_FAULTED : SURGISIM_STATE_READY;
            st = surgisim_ipc_server_reply(rcvid, 0, &resp, sizeof(surgisim_ipc_safety_decision_t));
        } else if (req.header.msg_type == SURGISIM_MSG_METRICS_REQUEST) {
            uint32_t plen = (uint32_t)(sizeof(surgisim_ipc_metrics_resp_t) - sizeof(surgisim_ipc_header_t));
            metrics.events_recorded = event_ring.events_recorded;
            metrics.events_dropped = event_ring.events_dropped;
            surgisim_ipc_init_header(&resp.header, SURGISIM_MSG_METRICS_RESPONSE, plen, req.header.sequence_num, req.header.correlation_id);
            resp.metrics_resp.metrics = metrics;
            st = surgisim_ipc_server_reply(rcvid, 0, &resp, sizeof(surgisim_ipc_metrics_resp_t));
        } else if (req.header.msg_type == SURGISIM_MSG_EVENTS_REQUEST) {
            uint32_t plen = (uint32_t)(sizeof(surgisim_ipc_events_resp_t) - sizeof(surgisim_ipc_header_t));
            uint32_t max_c = req.events_req.max_count;
            if (max_c == 0U || max_c > SURGISIM_IPC_MAX_EVT_BATCH) max_c = SURGISIM_IPC_MAX_EVT_BATCH;
            surgisim_ipc_init_header(&resp.header, SURGISIM_MSG_EVENTS_RESPONSE, plen, req.header.sequence_num, req.header.correlation_id);
            resp.events_resp.count = surgisim_event_ring_read_since(&event_ring, req.events_req.min_seq, resp.events_resp.events, max_c);
            st = surgisim_ipc_server_reply(rcvid, 0, &resp, sizeof(surgisim_ipc_events_resp_t));
        } else if (req.header.msg_type == SURGISIM_MSG_FAULT_INHIBIT) {
            bool peer_ok = srv.last_peer_valid;
#ifdef __QNX__
            peer_ok = peer_ok && (srv.last_peer_uid == 0U || srv.last_peer_uid == (uint32_t)geteuid());
#endif
            if (peer_ok && req.fault_inhibit.inhibit != 0U && strcmp(req.fault_inhibit.sender_name, "qnx_monitor") == 0) {
                uint32_t plen = (uint32_t)(sizeof(surgisim_ipc_pong_t) - sizeof(surgisim_ipc_header_t));
                surgisim_safety_engine_set_fault_inhibit(&engine, true);
                push_evt(&event_ring, SURGISIM_EVT_FAULT_LATCHED, SURGISIM_SEV_CRITICAL, NULL, req.fault_inhibit.reason_code, NULL, policy.policy_version, 0ULL);
                surgisim_ipc_init_header(&resp.header, SURGISIM_MSG_PONG, plen, req.header.sequence_num, req.header.correlation_id);
                snprintf(resp.pong.responder_name, sizeof(resp.pong.responder_name), "%s", "qnx_supervisor");
                resp.pong.timestamp_ns = now_ns;
                resp.pong.proc_state = SURGISIM_STATE_FAULTED;
                st = surgisim_ipc_server_reply(rcvid, 0, &resp, sizeof(surgisim_ipc_pong_t));
            } else {
                uint32_t plen = (uint32_t)(sizeof(surgisim_ipc_error_resp_t) - sizeof(surgisim_ipc_header_t));
                surgisim_ipc_init_header(&resp.header, SURGISIM_MSG_ERROR_RESPONSE, plen, req.header.sequence_num, req.header.correlation_id);
                resp.error_resp.error_code = SURGISIM_ERR_PROTOCOL_INVALID;
                snprintf(resp.error_resp.detail, sizeof(resp.error_resp.detail), "%s", "Unauthorized or invalid fault inhibit request");
                st = surgisim_ipc_server_reply(rcvid, 0, &resp, sizeof(surgisim_ipc_error_resp_t));
            }
        } else if (req.header.msg_type == SURGISIM_MSG_SHUTDOWN_REQUEST) {
            bool peer_ok = srv.last_peer_valid;
#ifdef __QNX__
            peer_ok = peer_ok && (srv.last_peer_uid == 0U || srv.last_peer_uid == (uint32_t)geteuid());
#endif
            if (!cfg.allow_ipc_shutdown || !peer_ok) {
                uint32_t plen = (uint32_t)(sizeof(surgisim_ipc_error_resp_t) - sizeof(surgisim_ipc_header_t));
                surgisim_ipc_init_header(&resp.header, SURGISIM_MSG_ERROR_RESPONSE, plen, req.header.sequence_num, req.header.correlation_id);
                resp.error_resp.error_code = SURGISIM_ERR_PROTOCOL_INVALID;
                snprintf(resp.error_resp.detail, sizeof(resp.error_resp.detail), "%s",
                         !cfg.allow_ipc_shutdown ? "IPC shutdown disabled by policy" : "Peer credential unauthorized");
                st = surgisim_ipc_server_reply(rcvid, 0, &resp, sizeof(surgisim_ipc_error_resp_t));
            } else {
                uint32_t plen = (uint32_t)(sizeof(surgisim_ipc_pong_t) - sizeof(surgisim_ipc_header_t));
                surgisim_ipc_init_header(&resp.header, SURGISIM_MSG_PONG, plen, req.header.sequence_num, req.header.correlation_id);
                snprintf(resp.pong.responder_name, sizeof(resp.pong.responder_name), "%s", "qnx_supervisor");
                resp.pong.timestamp_ns = now_ns;
                resp.pong.proc_state = SURGISIM_STATE_STOPPING;
                st = surgisim_ipc_server_reply(rcvid, 0, &resp, sizeof(surgisim_ipc_pong_t));
                surgisim_lifecycle_request_stop(&lc);
            }
        } else {
            uint32_t plen = (uint32_t)(sizeof(surgisim_ipc_error_resp_t) - sizeof(surgisim_ipc_header_t));
            surgisim_ipc_init_header(&resp.header, SURGISIM_MSG_ERROR_RESPONSE, plen, req.header.sequence_num, req.header.correlation_id);
            resp.error_resp.error_code = SURGISIM_ERR_PROTOCOL_INVALID;
            snprintf(resp.error_resp.detail, sizeof(resp.error_resp.detail), "%s", "Unsupported message type");
            st = surgisim_ipc_server_reply(rcvid, 0, &resp, sizeof(surgisim_ipc_error_resp_t));
        }
        if (st != SURGISIM_OK) {
            surgisim_log_event(SURGISIM_LOG_ERROR, "ipc", NULL, st, "MsgReply failed");
        }
    }

    surgisim_log_event(SURGISIM_LOG_INFO, "shutdown", NULL, SURGISIM_OK, "qnx_supervisor shutting down");
    surgisim_ipc_server_close(&srv);
    surgisim_lifecycle_cleanup(&lc);
    return EXIT_SUCCESS;
}
