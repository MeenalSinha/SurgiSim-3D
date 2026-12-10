# ADR-005: Host-to-QNX Communication Transport (Length-Prefixed TCP + HMAC-SHA256)

**Status:** ACCEPTED (mTLS upgrade option OPEN for Phase 9/12)  
**Context:** FastAPI runs on Host/Docker; QNX 8.0 runs in QEMU x86_64 (or target board).  
**Problem:** Select transport and framing between FastAPI `QnxBridgeClient` and `qnx_gateway`.  
**Alternatives:** (1) HTTP/REST inside QNX; (2) Serial/UART; (3) Persistent TCP socket with length-prefixed binary header (`SRT1`), bounded JSON payload, monotonic sequence, and HMAC-SHA256.  
**Selected Approach:** Length-prefixed TCP with HMAC-SHA256 integrity/authenticity and strict timeouts.  
**Reasons:** Minimal C footprint on QNX (no HTTP server/TLS stack bloat required for v1), deterministic framing, and works over QEMU virtio-net port forwarding.  
**Consequences & Risks:** If deployed across untrusted networks, wrap TCP in TLS/mTLS (tracked as OPEN enhancement).  
**Verification:** Phase 9 bridge tests + Phase 16 tamper/replay/timeout fault injection.
