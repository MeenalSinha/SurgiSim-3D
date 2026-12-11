# Phase 16 Issue Register

| ID | Component | Symptom | Root Cause | Resolution | Status |
|---|---|---|---|---|---|
| P16-001 | `tests/fault_injection/scenarios/test_native_ipc_failure.py` | Live QNX native `MsgSend` fault injection unavailable | QNX SDP 8.0 / QEMU not installed on Windows 11 host | Host stub verified to return `SURGISIM_ERR_NOT_READY`; live QEMU test marked **BLOCKED** | **BLOCKED (Native QNX)** |
