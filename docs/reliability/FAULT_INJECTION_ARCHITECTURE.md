# Fault Injection Architecture (Phase 16)

**Framework Root:** [tests/fault_injection/framework/](file:///c:/Users/Meenal%20Sinha/Downloads/SurgiSim-3D/tests/fault_injection/framework/)

## Controllers

| Controller | File | Responsibility |
|---|---|---|
| `FaultController` | `fault_controller.py` | Coordinates scenario lifecycle, fault activation, and teardown |
| `ProcessController` | `process_controller.py` | Manages isolated app/server lifecycles for crash/restart testing |
| `NetworkController` | `network_controller.py` | Injects TCP disconnects, truncated SRT1 frames, delayed responses, tampered HMAC bytes |
| `DatabaseController` | `database_controller.py` | Simulates DB unavailability and mid-transaction rollback failures |
| `QnxController` | `qnx_controller.py` | Controls `QnxTestDoubleServer` (`QNX_TEST_DOUBLE`) policy/health/delay/replay modes |
| `EvidenceCollector` | `evidence_collector.py` | Captures structured verification evidence per scenario |
