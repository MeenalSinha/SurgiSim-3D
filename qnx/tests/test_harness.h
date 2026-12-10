#ifndef SURGISIM_TEST_HARNESS_H
#define SURGISIM_TEST_HARNESS_H

#include <stdio.h>
#include <stdlib.h>

#define SURGISIM_TEST_SKIP_CODE 77

/*
 * Always-active test assertion macro.
 * Unlike <assert.h> assert(), this is NEVER compiled away by -DNDEBUG.
 */
#define TEST_ASSERT(cond)                                                       \
    do {                                                                        \
        if (!(cond)) {                                                          \
            fprintf(stderr, "TEST_ASSERT FAILED at %s:%d: %s\n",                \
                    __FILE__, __LINE__, #cond);                                 \
            exit(EXIT_FAILURE);                                                 \
        }                                                                       \
    } while (0)

#endif /* SURGISIM_TEST_HARNESS_H */
