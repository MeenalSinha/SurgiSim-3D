# Verification Summary (`v2.2.0`)

| Test Category | Passed | Failed | Skipped | Blocked | Tier |
|---|---:|---:|---:|---:|---|
| Backend Unit + Integration (`pytest -q`) | 132 | 0 | 1 | 0 | Host + SQLite + `QNX_TEST_DOUBLE` |
| Live PostgreSQL 17.9 | 1 | 0 | 0 | 0 | Host PostgreSQL 17.9 |
| Frontend ESLint | 0 errors | 0 | 0 | 0 | Host Node `v22.19.0` |
| Frontend Vitest | 11 | 0 | 0 | 0 | Host `jsdom` |
| Playwright E2E | 6 | 0 | 0 | 0 | Chromium 160 + isolated backend + `QNX_TEST_DOUBLE` |
| Fault Injection (Phase 16) | 15 | 0 | 0 | 1 (Native QNX) | Host + C11 + `QNX_TEST_DOUBLE` |
| Native C Debug (CTest) | 4 | 0 | 1 | 0 | MSVC `19.50` (`/W4 /WX`); `test_qnx_ipc` skipped |
| Native C Release (CTest) | 4 | 0 | 1 | 0 | MSVC `19.50` (`/W4 /WX`); `test_qnx_ipc` skipped |
| Native QNX 8.0 / QEMU (`qcc`, `mkqnximage`) | 0 | 0 | 0 | 1 | **BLOCKED** (QNX SDP 8.0 not installed) |
