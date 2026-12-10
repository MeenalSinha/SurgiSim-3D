#include <stdio.h>
#include <stdlib.h>
#include <time.h>

#ifdef __QNX__
#include <sys/neutrino.h>
#include <sys/syspage.h>
#endif

int main(void) {
    struct timespec ts;
    printf("SurgiSim-RT: hello_qnx starting...\n");

#ifdef __QNX__
    printf("Target OS: QNX Neutrino RTOS (compiled with QNX toolchain)\n");
#else
    printf("Target OS: Non-QNX host build (for QNX target, compile with qcc)\n");
#endif

    if (clock_gettime(CLOCK_MONOTONIC, &ts) == 0) {
        printf("CLOCK_MONOTONIC: %lld.%09ld s\n",
               (long long)ts.tv_sec, ts.tv_nsec);
    } else {
        perror("clock_gettime");
        return EXIT_FAILURE;
    }

    printf("SurgiSim-RT: hello_qnx exiting cleanly.\n");
    return EXIT_SUCCESS;
}
