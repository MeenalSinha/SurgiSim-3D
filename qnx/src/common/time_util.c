#define _POSIX_C_SOURCE 200809L
#include "surgisim/common/time_util.h"
#include <stdio.h>
#include <time.h>

#ifdef _WIN32
#include <windows.h>
#endif

surgisim_status_t surgisim_monotonic_ns(uint64_t *out_ns) {
    if (out_ns == NULL) {
        return SURGISIM_ERR_INVALID_ARG;
    }
#ifdef _WIN32
    static LARGE_INTEGER freq = {0};
    LARGE_INTEGER counter;
    uint64_t q, f, sec, rem;
    if (freq.QuadPart == 0) {
        if (!QueryPerformanceFrequency(&freq) || freq.QuadPart <= 0) {
            return SURGISIM_ERR_IO;
        }
    }
    if (!QueryPerformanceCounter(&counter) || counter.QuadPart < 0) {
        return SURGISIM_ERR_IO;
    }
    q = (uint64_t)counter.QuadPart;
    f = (uint64_t)freq.QuadPart;
    sec = q / f;
    rem = q % f;
    *out_ns = (sec * 1000000000ULL) + ((rem * 1000000000ULL) / f);
    return SURGISIM_OK;
#else
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0) {
        return SURGISIM_ERR_IO;
    }
    *out_ns = ((uint64_t)ts.tv_sec * 1000000000ULL) + (uint64_t)ts.tv_nsec;
    return SURGISIM_OK;
#endif
}

surgisim_status_t surgisim_utc_iso8601(char *buf, uint32_t buf_len) {
    time_t now;
    struct tm tm_utc;

    if (buf == NULL || buf_len < 21U) {
        return SURGISIM_ERR_INVALID_ARG;
    }
    now = time(NULL);
#ifdef _WIN32
    if (gmtime_s(&tm_utc, &now) != 0) {
        return SURGISIM_ERR_IO;
    }
#else
    if (gmtime_r(&now, &tm_utc) == NULL) {
        return SURGISIM_ERR_IO;
    }
#endif
    if (strftime(buf, buf_len, "%Y-%m-%dT%H:%M:%SZ", &tm_utc) == 0) {
        return SURGISIM_ERR_IO;
    }
    return SURGISIM_OK;
}
