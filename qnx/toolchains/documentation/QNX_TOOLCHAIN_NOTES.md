# QNX SDP 8.0 Toolchain Notes

- **Target Compiler:** `qcc` (`-Vgcc_ntox86_64`) / `q++` (`-Vgcc_ntox86_64_cxx`)
- **Host Selection:** Windows 10/11 supports QNX SDP 8.0 native cross-compilation, while the official QNX SDP 8.0 QEMU Quick Start Target Image (`com.qnx.qnx800.quickstart.qemu`) specifies **Ubuntu 22.04 LTS or 24.04 LTS** (natively or via WSL2 on Windows).
- **Recommended Reproducible Setup:** Install Ubuntu 24.04 LTS on WSL2, install QNX Software Center + QNX SDP 8.0 + `com.qnx.qnx800.quickstart.qemu` inside Ubuntu WSL2, and run both `qcc` builds and `mkqnximage --run` from the same WSL2 environment.
