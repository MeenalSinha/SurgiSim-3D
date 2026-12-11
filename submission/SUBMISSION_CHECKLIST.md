# QNX Global Hackathon 2026 Submission Checklist

## 1. Submission Content Readiness — **READY**
- [x] Project overview, problem/solution, tech stack, and QNX integration docs
- [x] 5 editable Mermaid architecture diagrams (`submission/diagrams/*.mmd`)
- [x] Genuine verification, fault-injection, and host benchmark summaries
- [x] Silent video storyboard, demo script, and 14-slide presentation outline
- [x] Real application screenshots (`submission/screenshots/`) & raw benchmark JSON/CSVs (`submission/benchmarks/`)
- [x] Zero secrets, zero proprietary QNX SDK files, explicit non-clinical research disclaimer

## 2. Technical Verification Readiness — **HOST-VERIFIED (NATIVE QNX BLOCKED)**
- [x] Backend unit + integration (`132 passed, 1 skipped`)
- [x] Live PostgreSQL 17.9 (`1 passed`)
- [x] Fault injection (`15/15 passed` on host)
- [x] Frontend ESLint (`0` errors), Vitest (`11/11`), Vite build (`693` modules), Playwright E2E (`6/6 passed`)
- [x] C11 Debug & Release CTest (`4/5 passed`, `test_qnx_ipc` skipped on host)
- [ ] **BLOCKED:** Native QNX SDP 8.0 cross-compilation (`qcc`), QEMU boot, and live QNX IPC benchmarks (`NFR-004`/`005`/`007`) — requires licensed QNX SDP 8.0 environment before external competition submission if live QNX binary execution is mandatory.
