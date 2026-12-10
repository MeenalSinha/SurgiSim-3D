# QNX 8.0 QEMU Target Guide

1. **Install QEMU Build/Runtime Dependencies on Ubuntu 24.04 (WSL2):**
   Install QEMU (`qemu-system-x86_64`) and QNX Quick Start dependencies per official QNX SDP 8.0 documentation (`bison`, `flex`, `libepoxy-dev`, `meson`, `ninja-build`, `pkg-config`, `libsdl2-dev`, `libvirglrenderer-dev`, etc.).
2. **Unpack Official Quick Start Image:**
   ```bash
   cd ~/qnx800/images/qemu
   ./unpack_qemu_image.sh
   ```
3. **Launch Target:**
   ```bash
   export QNX_QEMU_IMAGE_DIR="$HOME/qnx800/images/qemu/qemu"
   ./qnx/scripts/qemu/start_qemu.sh
   ```
4. **Verify Networking & Binary Execution:**
   - Open terminal inside QEMU QNX 8.0 desktop, run `ifconfig` to obtain target IP.
   - Copy `hello_qnx` via `scp` and run `./hello_qnx`.
   - Shut down cleanly via `shutdown` in the QNX shell or `./qnx/scripts/qemu/stop_qemu.sh`.
