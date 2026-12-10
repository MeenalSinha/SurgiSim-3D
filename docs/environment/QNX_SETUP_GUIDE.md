# QNX SDP 8.0 Setup Guide (Manual Prerequisite)

Because QNX Software Center requires manual QNX account authentication and license acceptance, follow these steps to provision QNX SDP 8.0:

1. **Install Ubuntu 24.04 LTS on WSL2 (Windows 11):**
   ```powershell
   wsl --install -d Ubuntu-24.04
   ```
2. **Register & Install QNX Software Center (QSC):**
   - Obtain a valid QNX SDP 8.0 license (e.g., QNX Everywhere non-commercial license) from `https://www.qnx.com/`.
   - Download and install QNX Software Center inside Ubuntu 24.04 (or Windows). Never store credentials in scripts or Git.
3. **Install QNX SDP 8.0 & QEMU Quick Start Target Image:**
   - In QSC, install **QNX Software Development Platform 8.0** (`x86_64` toolchain).
   - Uncheck *"Show Only Latest Version"* if needed and install **QNX SDP 8.0 Quick Start Target Image for QEMU** (`com.qnx.qnx800.quickstart.qemu`).
4. **Initialize & Verify in Repo:**
   ```bash
   QNX_SDP_ROOT="$HOME/qnx800" source qnx/scripts/setup_environment/setup_qnx_env.sh
   ./qnx/scripts/check_environment/check_qnx_env.sh
   ```
5. **Compile & Run `hello_qnx`:**
   ```bash
   make -C qnx/examples/hello_qnx
   file qnx/examples/hello_qnx/build/hello_qnx
   ```
