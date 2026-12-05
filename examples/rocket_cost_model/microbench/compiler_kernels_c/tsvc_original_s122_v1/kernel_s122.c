/* Original portable TSVC s122 loop, isolated from the suite selector. */
#include "common.h"
extern void progress(const char *phase);
void tsvc_original_s122(struct args_t *args) {
    initialize_original_s122();
    progress("init-complete");
    progress("kernel-start");
    BENCH_START(args);
    int j, k;
    for (int nl = 0; nl < ntimes; nl++) {
        j = 1;
        k = 0;
        for (int i = 0; i < LEN; i += 1) {
            k += j;
            a[i] += b[LEN - k];
        }
        dummy(a, b, c, d, e, aa, bb, cc, 0.);
    }
    BENCH_STOP(args);
    progress("kernel-complete");
}
