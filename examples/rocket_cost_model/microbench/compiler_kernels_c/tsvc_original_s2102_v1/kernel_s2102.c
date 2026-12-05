/* Original portable TSVC s2102 loop, isolated from the suite driver. */
#include "common.h"
void tsvc_original_s2102(struct args_t *args) {
    initialize_original_s2102();
    progress("init-complete");
    progress("kernel-start");
    BENCH_START(args);
    for (int nl = 0; nl < 100 * (ntimes / LEN2); nl++) {
        for (int i = 0; i < LEN2; i++) {
            for (int j = 0; j < LEN2; j++)
                aa[j][i] = (float)0.;
            aa[i][i] = (float)1.;
        }
        dummy(a, b, c, d, e, aa, bb, cc, 0.);
    }
    BENCH_STOP(args);
    progress("kernel-complete");
}
