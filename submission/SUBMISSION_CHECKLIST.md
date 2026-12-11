# QNX Global Hackathon 2026 Submission Checklist

## 1. Submission Content Readiness — **COMPLETE (With Pending Rendered Media Notes)**
- [x] Project overview, problem/solution, tech stack, and QNX integration docs (`submission/`)
- [x] 5 editable Mermaid architecture diagrams (`submission/diagrams/*.mmd`)
- [x] Genuine Chromium UI screenshots (`submission/screenshots/{login,workstation}.png`) & raw benchmark JSON/CSVs (`submission/benchmarks/`)
- [x] Editable demo script (`DEMO_SCRIPT.md`), 3-minute silent video storyboard (`VIDEO_STORYBOARD.md`), and 14-slide outline (`PRESENTATION_OUTLINE.md`)
- [x] Zero secrets, zero proprietary QNX SDK files, explicit non-clinical research disclaimer
- [ ] *Pending Optional/Competition Format Exports:* If the competition portal requires a rendered `.mp4` video file or `.pptx` slide deck rather than the editable storyboard (`VIDEO_STORYBOARD.md`) and slide outline (`PRESENTATION_OUTLINE.md`), render those from the provided storyboard/outline before upload.

## 2. Technical Verification Readiness — **HOST-VERIFIED (NATIVE QNX BLOCKED)**
- [x] Backend unit + integration + live PG17 regression suites
- [x] Fault injection (`15/15 passed` on host + `QNX_TEST_DOUBLE` + C11 engine)
- [x] Frontend ESLint, Vitest, Vite build, Playwright E2E
- [x] C11 Debug & Release CTest (`4/5 passed`, `test_qnx_ipc` skipped on host)
- [ ] **BLOCKED:** Native QNX SDP 8.0 cross-compilation (`qcc`), QEMU boot, and live QNX IPC benchmarks (`NFR-004`/`005`/`007`) — requires licensed QNX SDP 8.0 environment.
