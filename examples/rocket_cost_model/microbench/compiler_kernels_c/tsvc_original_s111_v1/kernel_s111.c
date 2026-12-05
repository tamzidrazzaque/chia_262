/*
 * Isolated original TSVC s111 kernel from the 2013 portable TSVC archive.
 * Keep the original odd-index loop and no-op dummy call; replace only suite
 * timing/reporting with the bounded target-cycle harness and oracle.
 */
#include "common.h"
extern void progress(const char *phase);
void tsvc_original_s111(struct args_t *args) {
    initialize_original_s111();
    progress("init-complete");
    progress("kernel-start");
    BENCH_START(args);
    for (int nl = 0; nl < 2 * ntimes; nl++) {
        for (int i = 1; i < LEN; i += 2) {
            a[i] = a[i - 1] + b[i];
        }
        dummy(a, b, c, d, e, aa, bb, cc, 0.);
    }
    BENCH_STOP(args);
    progress("kernel-complete");
}
