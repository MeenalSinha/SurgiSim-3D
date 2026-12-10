# QNX 8.0 Environment Report — SurgiSim-RT

**Date:** 2026-12-10  
**Overall Status:** **BLOCKED — QNX SDP 8.0 & QEMU NOT INSTALLED**

---

## 1. Host Configuration (Observed)
- **OS:** Microsoft Windows (`Microsoft Windows NT 10.0.26300.0`, 64-bit, `X64`)
- **CPU:** 16 logical processors
- **WSL2:** Installed (`docker-desktop` distro running); **no Ubuntu 22.04/24.04 distro installed**.
- **Host Build Tools:** Visual Studio 18 BuildTools (`MSVC 19.50.35728.0` / toolset `14.50.35717` `Hostx64\x64\cl.exe`, `CMake 4.2`, `CTest`, `NMake`), `Python 3.14.2`, `Node.js v22.19.0`, `Docker 29.5.3`.

## 2. QNX SDP 8.0 & QEMU Availability (Observed)

| Item | Expected Role | Actual Availability | Status |
|---|---|---|---|
| `QNX_HOST` / `QNX_TARGET` / `QNX_CONFIGURATION` | QNX SDP 8.0 environment variables | Unset / Empty | **NOT CONFIGURED** |
| `qcc` / `q++` | QNX C/C++ cross-compilers | Not found | **NOT INSTALLED** |
| `make` | Build automation | Not found | **NOT INSTALLED** |
| `mkqnximage` | QNX target image & QEMU runner | Not found | **NOT INSTALLED** |
| `qemu-system-x86_64` | x86_64 QEMU emulator | Not found | **NOT INSTALLED** |
| `com.qnx.qnx800.quickstart.qemu` | Official QNX 8.0 QEMU target image | Not found | **NOT INSTALLED** |

## 3. Development-Host Architecture Selection
Per official QNX SDP 8.0 documentation:
- QNX SDP 8.0 supports Windows 10/11 and Ubuntu 22.04/24.04 for cross-compilation, **but** the official QNX SDP 8.0 Quick Start Target Image for QEMU (`com.qnx.qnx800.quickstart.qemu`) specifies **Ubuntu 22.04 LTS or 24.04 LTS** (`unpack_qemu_image.sh` + `mkqnximage --run`).
- **Selected Configuration:** **Ubuntu 24.04 LTS under WSL2** on this Windows 11 host (single unified environment for both `qcc` cross-compilation and QEMU execution).

## 4. Cross-Compilation & Execution Results
- `qnx/examples/hello_qnx/`: Source (`src/main.c`) and `Makefile` created.
- **QNX Cross-Compilation (`qcc`):** **BLOCKED** (QNX SDP 8.0 not installed).
- **QEMU Execution:** **BLOCKED** (QEMU and QNX Quick Start Target Image not installed).
- **Host-side Check Script (`check_qnx_env.ps1`):** Executed and verified to cleanly detect and report all missing QNX variables/binaries with exit code `1`.
