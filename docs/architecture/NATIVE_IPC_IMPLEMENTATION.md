# Native IPC Implementation (Phase 4) — SurgiSim-RT

**Project:** SurgiSim-RT  
**Date:** 2026-12-10  
**Target APIs:** QNX SDP 8.0 (`name_attach`, `name_open`, `name_detach`, `name_close`, `MsgReceive`, `MsgReply`, `MsgError`, `MsgSend`, `TimerTimeout`)

---

## 1. Process Architecture & Endpoint Discovery
- **`qnx_supervisor`:** Opens named channel via `name_attach(NULL, cfg.supervisor_service_name, 0)` (maps to `/dev/name/local/<service>`), handles `_IO_CONNECT` from `name_open()`, validates incoming envelopes, and services `PING`, `HEALTH_REQUEST`, and `SHUTDOWN_REQUEST`.
- **`qnx_gateway`:** Connects via `name_open(cfg.supervisor_service_name, 0)` and exercises synchronous `PING` -> `PONG` correlation. (External FastAPI TCP bridge is deferred to Phase 9.)
- **`qnx_monitor`:** Connects via `name_open()` and queries `HEALTH_REQUEST` -> `HEALTH_RESPONSE` (`ready`, `policy_version`, `uptime_ns`, `requests_handled`). (Full `CLOCK_MONOTONIC` watchdog fault latching is deferred to Phase 7.)

## 2. Bounded Blocking IPC (`TimerTimeout`)
Because `MsgSend()` does not accept a timeout parameter directly, `surgisim_ipc_client_send_recv()` arms a one-shot kernel timeout immediately before `MsgSend()` using:
```c
TimerTimeout(CLOCK_MONOTONIC, _NTO_TIMEOUT_SEND | _NTO_TIMEOUT_REPLY, NULL, &timeout_ns, NULL);
```
Both `_NTO_TIMEOUT_SEND` and `_NTO_TIMEOUT_REPLY` are set so the client unblocks with `errno == ETIMEDOUT` -> `SURGISIM_ERR_IPC_TIMEOUT` whether the server has not yet called `MsgReceive()` or is delayed before `MsgReply()`.

## 3. Protocol Validation & Correlation
- Centralized in `qnx/include/surgisim/protocol/ipc_messages.h` (`SURGISIM_IPC_MAGIC = 0x53525431`, `SURGISIM_IPC_PROTO_VERSION = 1`).
- `surgisim_ipc_validate_envelope()` rejects bad magic, unsupported protocol versions, unknown message types, zero `correlation_id`, non-zero `reserved`, truncated/mismatched `payload_len`, and messages exceeding `max_message_bytes`.
- `surgisim_ipc_client_send_recv()` verifies `resp->header.correlation_id == req->header.correlation_id` and `sequence_num` match.
