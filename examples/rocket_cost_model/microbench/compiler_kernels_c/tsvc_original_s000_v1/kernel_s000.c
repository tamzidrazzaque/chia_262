/*
 * Isolated original TSVC s000 kernel from the 2013 TSVC.tar.gz archive.
 * The nested loop and dummy call are copied from the original s000 body;
 * timing and suite-wide checksum/reporting are replaced by the checked-in
 * target-cycle harness and an independent full-array oracle in driver.c.
 */
#include "common.h"
extern void progress(const char *phase);
void tsvc_original_s000(struct args_t *args) {
    initialize_original_s000();
    progress("init-complete");
    progress("kernel-start");
    BENCH_START(args);
    for (int nl = 0; nl < 2 * ntimes; nl++) {
        for (int i = 0; i < LEN; i++) {
            X[i] = Y[i] + 1;
        }
        dummy(X, Y, Z, U, V, aa, bb, cc, 0.);
    }
    BENCH_STOP(args);
    progress("kernel-complete");
}
