/*
 * Isolated original TSVC s112 kernel from the 2013 portable TSVC archive.
 * Preserve its reverse traversal and no-op dummy call; use the bounded target
 * cycle harness and independent post-timing full-array oracle.
 */
#include "common.h"
extern void progress(const char *phase);
void tsvc_original_s112(struct args_t *args) {
    initialize_original_s112();
    progress("init-complete");
    progress("kernel-start");
    BENCH_START(args);
    for (int nl = 0; nl < 3 * ntimes; nl++) {
        for (int i = LEN - 2; i >= 0; i--) {
            a[i + 1] = a[i] + b[i];
        }
        dummy(a, b, c, d, e, aa, bb, cc, 0.);
    }
    BENCH_STOP(args);
    progress("kernel-complete");
}
