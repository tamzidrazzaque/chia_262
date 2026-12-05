#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "common.h"
static uint64_t input_hash(const float *p) {
    uint64_t h = UINT64_C(14695981039346656037);
    for (int i = 0; i < LEN; i++) {
        uint32_t bits; memcpy(&bits, p + i, sizeof(bits));
        for (int b = 0; b < 4; b++) { h ^= (uint8_t)(bits >> (8*b)); h *= UINT64_C(1099511628211); }
    }
    return h;
}
int main(void) {
    if (progress_init() != 0) return 126;
    progress("main-entry");
    struct args_t args = {0};
    tsvc_original_s31111(&args);
    float expected = 0.f;
    for (int chunk = 0; chunk < 8; chunk++)
        for (int i = 0; i < 4; i++) expected += a[chunk * 4 + i];
    int mismatch = !isfinite(args.result) || fabsf(args.result - expected) > 1.0e-5f * fmaxf(1.f, fabsf(expected));
    uint64_t hash = input_hash(a);
    progress(mismatch ? "oracle-fail" : "oracle-pass");
    printf("TSVC_ORIGINAL_RESULT|kernel=s31111|cycles=%llu|actual=%a|expected=%a|input_fnv=%016llx|mismatches=%d\n",
           (unsigned long long)(args.c2 - args.c1), args.result, expected,
           (unsigned long long)hash, mismatch);
    progress("main-complete");
    return mismatch;
}
