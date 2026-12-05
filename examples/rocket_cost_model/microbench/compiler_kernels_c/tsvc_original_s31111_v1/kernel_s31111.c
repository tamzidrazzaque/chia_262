/* Original portable TSVC s31111/test loop, extracted without suite dispatch. */
#include "common.h"
static float test(float *A) {
    float s = (float)0.0;
    for (int i = 0; i < 4; i++) s += A[i];
    return s;
}
void tsvc_original_s31111(struct args_t *args) {
    initialize_original_s31111();
    progress("init-complete");
    progress("kernel-start");
    float sum = (float)0.0;
    BENCH_START(args);
    for (int nl = 0; nl < 2000 * ntimes; nl++) {
        sum = (float)0.0;
        sum += test(a);
        sum += test(&a[4]);
        sum += test(&a[8]);
        sum += test(&a[12]);
        sum += test(&a[16]);
        sum += test(&a[20]);
        sum += test(&a[24]);
        sum += test(&a[28]);
        dummy(a, b, c, d, e, aa, bb, cc, sum);
    }
    BENCH_STOP(args);
    args->result = sum;
    progress("kernel-complete");
}
