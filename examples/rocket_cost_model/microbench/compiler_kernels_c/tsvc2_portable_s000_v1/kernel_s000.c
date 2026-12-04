/* s000 C loop extracted from UoB-HPC/TSVC_2 src/tsvc.c at commit 911fc639b933df38a7728477ce4b2e68e9c8eeff.
 * The loop body is unchanged. Only gettimeofday boundaries are replaced with the same checked-in target-cycle macros, and progress markers are placed outside the timed region. */
#include <stdint.h>
#include "common.h"
#include "array_defs.h"
extern void progress(const char *);
real_t s000(struct args_t * func_args)
{

//    linear dependence testing
//    no dependence - vectorizable

    initialise_arrays(__func__);
    progress("kernel-start");
    BENCH_START(func_args);

    for (int nl = 0; nl < 2*iterations; nl++) {
        for (int i = 0; i < LEN_1D; i++) {
            a[i] = b[i] + 1;
        }
        dummy((real_t*)a, (real_t*)b, (real_t*)c, (real_t*)d, (real_t*)e, aa, bb, cc, 0.);
    }

    BENCH_STOP(func_args);
    progress("kernel-complete");
    return calc_checksum(__func__);
}
