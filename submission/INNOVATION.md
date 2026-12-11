# Engineering Innovation

The central innovation of SurgiSim-RT is **strict architectural separation between analytical intelligence and independent deterministic safety supervision**:

- Analytical agents never hold final safety authority.
- Every proposed action must pass an authenticated (`SRT1` + `HMAC-SHA256`), replay-protected boundary to an independent C11 safety supervisor.
- Any supervision failure (timeout, crash, tampered HMAC, policy hash mismatch, stale response, missed deadline, or tripped watchdog) automatically triggers `FAIL_CLOSED` (`can_proceed = false`) across backend arbitration, database audit persistence, and frontend UI banners.
