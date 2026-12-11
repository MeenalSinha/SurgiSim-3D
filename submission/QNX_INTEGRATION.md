# QNX 8.0 Integration Architecture

- **`qnx_supervisor`:** Loads and canonical-hashes `safety_policy.example.json`, evaluates 3D anatomical bounds/zones (`ALLOW`/`FLAG`/`BLOCK`), enforces `CLOCK_MONOTONIC` deadlines, and inhibits approvals when fault-latched or when mandatory monitor supervision is stale.
- **`qnx_gateway`:** Terminates `SRT1` TCP frames, verifies `HMAC-SHA256` and replay sequence numbers, and bridges requests to native QNX `MsgSend`/`MsgReceive`/`MsgReply`.
- **`qnx_monitor`:** Tracks heartbeats, consecutive misses, fault latching, recovery thresholds, and bounded telemetry histograms.
- **Verification Boundary:** All portable C11 modules (`surgisim_common`) pass Debug & Release CTest (`4/5` passed; `test_qnx_ipc` skipped on non-QNX host). Native `qcc` compilation and QEMU boot remain **BLOCKED** pending QNX SDP 8.0 installation.
